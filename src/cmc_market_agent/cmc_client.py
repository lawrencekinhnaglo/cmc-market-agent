"""HTTP client for the CoinMarketCap Pro API, keyless public API, and fixtures."""

from __future__ import annotations

import json
import time
from typing import Any

import httpx

from .config import (
    API_KEY_HEADER,
    KEYLESS_API_BASE,
    PRO_API_BASE,
    USER_AGENT,
    DataMode,
    fixtures_dir,
    get_api_key,
    resolve_data_mode,
)
from .normalize import as_asset_list, pick_quote, quote_map, status_message, status_ok, tag_slugs


class CmcApiError(RuntimeError):
    def __init__(self, message: str, *, status_code: int | None = None, error_code: Any = None):
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code


class CmcClient:
    """Thin client around official CMC REST paths.

    Authenticated Pro calls send X-CMC_PRO_API_KEY from CMC_API_KEY only.
    The key is never written to returned payloads, logs, or exception messages.
    """

    def __init__(self, mode: DataMode | None = None, timeout: float = 20.0):
        self.mode = mode or resolve_data_mode()
        self.timeout = timeout
        self._manifest = self._load_manifest() if self.mode is DataMode.FIXTURES else {}

    def describe(self) -> dict[str, Any]:
        info: dict[str, Any] = {
            "data_mode": self.mode.value,
            "authenticated": self.mode is DataMode.PRO,
            "api_key_present": bool(get_api_key()),
        }
        if self.mode is DataMode.FIXTURES:
            info["fixture_label"] = self._manifest.get("label")
            info["fixture_note"] = self._manifest.get("note")
            info["fixture_source"] = self._manifest.get("source_base")
        elif self.mode is DataMode.PRO:
            info["base_url"] = PRO_API_BASE
        else:
            info["base_url"] = KEYLESS_API_BASE
        return info

    def request(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        clean = _clean_params(params or {})
        if self.mode is DataMode.FIXTURES:
            payload = self._from_fixtures(path, clean)
        else:
            payload = self._from_http(path, clean)
        payload = dict(payload)
        extra_meta = payload.pop("_fixture_meta", {})
        payload["_meta"] = {
            "data_mode": self.mode.value,
            "path": path,
            "params": clean,
            **self._capture_meta(path),
            **extra_meta,
        }
        return payload

    def quotes_latest(
        self,
        *,
        symbol: str | None = None,
        slug: str | None = None,
        id: str | None = None,
        convert: str = "USD",
        skip_invalid: bool = True,
        aux: str | None = None,
    ) -> dict[str, Any]:
        params = {
            "symbol": symbol,
            "slug": slug,
            "id": id,
            "convert": convert,
            "skip_invalid": str(skip_invalid).lower(),
            "aux": aux,
        }
        return self.request("/v3/cryptocurrency/quotes/latest", params)

    def listings_latest(self, **params: Any) -> dict[str, Any]:
        return self.request("/v3/cryptocurrency/listings/latest", params)

    def cryptocurrency_info(
        self,
        *,
        symbol: str | None = None,
        slug: str | None = None,
        id: str | None = None,
    ) -> dict[str, Any]:
        return self.request("/v2/cryptocurrency/info", {"symbol": symbol, "slug": slug, "id": id})

    def global_metrics(self, convert: str = "USD") -> dict[str, Any]:
        return self.request("/v1/global-metrics/quotes/latest", {"convert": convert})

    def fear_and_greed(self) -> dict[str, Any]:
        return self.request("/v3/fear-and-greed/latest")

    def altcoin_season(self) -> dict[str, Any]:
        return self.request("/v1/altcoin-season-index/latest")

    def price_conversion(
        self,
        *,
        amount: float,
        symbol: str | None = None,
        id: str | None = None,
        convert: str = "USD",
    ) -> dict[str, Any]:
        targets = [item.strip().upper() for item in str(convert or "USD").split(",") if item.strip()]
        if not targets:
            targets = ["USD"]
        params = {"amount": amount, "symbol": symbol, "id": id, "convert": ",".join(targets)}
        try:
            return self.request("/v2/tools/price-conversion", params)
        except CmcApiError as exc:
            if len(targets) <= 1 or not _is_single_convert_plan_limit(exc):
                raise
            parts = [
                self.request(
                    "/v2/tools/price-conversion",
                    {"amount": amount, "symbol": symbol, "id": id, "convert": target},
                )
                for target in targets
            ]
            return _merge_conversion_payloads(parts, targets)

    def _from_http(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        if self.mode is DataMode.PRO:
            key = get_api_key()
            if not key:
                raise CmcApiError("CMC_API_KEY is not set; cannot call the Pro API.")
            base = PRO_API_BASE
            headers = {
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
                API_KEY_HEADER: key,
            }
        else:
            base = KEYLESS_API_BASE
            headers = {"Accept": "application/json", "User-Agent": USER_AGENT}

        url = f"{base}{path}"
        last_error: Exception | None = None
        for attempt in range(4):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    response = client.get(url, params=params, headers=headers)
            except httpx.HTTPError as exc:
                last_error = CmcApiError(f"Network error calling {path}: {type(exc).__name__}")
                time.sleep(min(2**attempt, 8))
                continue

            payload: dict[str, Any]
            try:
                payload = response.json()
            except ValueError as exc:
                raise CmcApiError(
                    f"Non-JSON response from {path} (HTTP {response.status_code})",
                    status_code=response.status_code,
                ) from exc

            if response.status_code == 429 or str((payload.get("status") or {}).get("error_code")) in {"429", "1022"}:
                if attempt < 3:
                    time.sleep(min(2**attempt, 8))
                    continue
                raise CmcApiError(
                    status_message(payload) or f"Rate limited on {path}",
                    status_code=response.status_code,
                    error_code=(payload.get("status") or {}).get("error_code"),
                )
            if response.status_code >= 400 or not status_ok(payload):
                raise CmcApiError(
                    status_message(payload) or f"HTTP {response.status_code} from {path}",
                    status_code=response.status_code,
                    error_code=(payload.get("status") or {}).get("error_code"),
                )
            return payload

        raise last_error or CmcApiError(f"Failed to call {path}")

    def _from_fixtures(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        if path == "/v2/tools/price-conversion":
            return self._fixture_conversion(params)

        if path == "/v3/cryptocurrency/listings/latest":
            spec = self._listings_snapshot_spec(params)
            payload = _read_json(fixtures_dir() / spec["file"])
            return self._filter_listings_fixture(payload, params, spec)

        files = (self._manifest.get("files") or {})
        entry = files.get(path)
        if not entry:
            raise CmcApiError(f"No fixture captured for {path}. Use a live key or keyless mode.")
        payload = _read_json(fixtures_dir() / entry["file"])
        if path == "/v3/cryptocurrency/quotes/latest":
            payload = self._filter_quotes_fixture(payload, params)
        elif path == "/v2/cryptocurrency/info":
            payload = self._filter_info_fixture(payload, params)
        return payload

    def _filter_quotes_fixture(self, payload: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
        assets = as_asset_list(payload.get("data"))
        # Also let the richer listings snapshot answer symbols that were not in the quotes capture.
        listings = self._listings_snapshot_assets()
        seen_ids = {item.get("id") for item in assets}
        for item in listings:
            if item.get("id") not in seen_ids:
                assets.append(item)
                seen_ids.add(item.get("id"))

        selected = _select_by_identifiers(assets, params)
        if not selected and not any(params.get(key) for key in ("symbol", "slug", "id")):
            selected = assets
        result = dict(payload)
        result["data"] = selected
        result["status"] = dict(payload.get("status") or {})
        return result

    def _listings_snapshot_spec(self, params: dict[str, Any]) -> dict[str, Any]:
        """Pick the fixture listings snapshot that matches the requested sort when one exists.

        Live Pro/keyless calls send sort= to /v3/cryptocurrency/listings/latest. Fixture
        mode cannot do that, so a percent_change_24h request uses the snapshot captured
        with that same sort rather than re-ranking the short market-cap slice.
        """
        sort = str(params.get("sort") or "market_cap")
        snapshots = self._manifest.get("listings_snapshots") or {}
        if sort in snapshots:
            spec = dict(snapshots[sort])
            spec["requested_sort"] = sort
            spec["sort_mismatch"] = False
            return spec
        if "market_cap" in snapshots:
            spec = dict(snapshots["market_cap"])
            spec["requested_sort"] = sort
            spec["sort_mismatch"] = sort != "market_cap"
            return spec
        entry = (self._manifest.get("files") or {}).get("/v3/cryptocurrency/listings/latest") or {}
        if not entry.get("file"):
            raise CmcApiError("No listings fixture captured. Use a live key or keyless mode.")
        return {
            "file": entry["file"],
            "captured_at_utc": entry.get("captured_at_utc"),
            "captured_request": entry.get("request"),
            "universe_sort": "market_cap",
            "requested_sort": sort,
            "sort_mismatch": sort != "market_cap",
        }

    def _filter_listings_fixture(
        self,
        payload: dict[str, Any],
        params: dict[str, Any],
        spec: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        convert = str(params.get("convert") or "USD").upper()
        if convert and convert != "USD":
            raise CmcApiError(
                "The fixture snapshot only includes USD quotes. "
                "Set CMC_API_KEY (or CMC_DATA_MODE=keyless) for other convert currencies."
            )
        spec = spec or self._listings_snapshot_spec(params)
        assets = list(as_asset_list(payload.get("data")))
        snapshot_size = len(assets)
        assets = [item for item in assets if _passes_listing_filters(item, params, convert)]
        sort_field = str(params.get("sort") or "market_cap")
        reverse = str(params.get("sort_dir") or "desc").lower() != "asc"
        assets.sort(key=lambda item: _sort_value(item, sort_field, convert), reverse=reverse)
        start = max(int(params.get("start") or 1), 1)
        limit = int(params.get("limit") or 15)
        sliced = assets[start - 1 : start - 1 + limit]
        result = dict(payload)
        result["data"] = sliced
        status = dict(payload.get("status") or {})
        status["total_count"] = len(assets)
        captured_request = spec.get("captured_request") or "a frozen listings snapshot"
        universe_sort = spec.get("universe_sort") or "market_cap"
        if spec.get("sort_mismatch"):
            notice = (
                f"FIXTURE: no snapshot was captured with sort={sort_field}. "
                f"These rows are sorted locally among the {snapshot_size} assets in "
                f"{captured_request}. That is not a global CMC ranking for {sort_field}."
            )
        else:
            notice = (
                f"FIXTURE: these rows come from a frozen snapshot of "
                f"{captured_request} ({snapshot_size} assets, captured sort={universe_sort}), "
                "not a live listings call. Filters and pagination are applied locally to that snapshot."
            )
        status["notice"] = notice
        result["status"] = status
        result["_fixture_meta"] = {
            "fixture": True,
            "captured_at_utc": spec.get("captured_at_utc"),
            "disclaimer": (
                "FIXTURE SNAPSHOT — not live market data. "
                f"Captured from the Keyless Public API at {spec.get('captured_at_utc') or 'unknown time'}."
            ),
            "sort_scope": {
                "mode": "fixture_snapshot",
                "snapshot_size": snapshot_size,
                "snapshot_sort": universe_sort,
                "requested_sort": sort_field,
                "matched_snapshot": not spec.get("sort_mismatch"),
                "captured_request": captured_request,
                "note": notice,
            },
        }
        return result

    def _filter_info_fixture(self, payload: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
        data = payload.get("data") or {}
        if not isinstance(data, dict):
            return payload
        assets = list(data.values())
        selected = _select_by_identifiers(assets, params) if any(params.get(k) for k in ("symbol", "slug", "id")) else assets
        result = dict(payload)
        result["data"] = {str(item.get("id")): item for item in selected}
        return result

    def _fixture_conversion(self, params: dict[str, Any]) -> dict[str, Any]:
        amount = float(params.get("amount") or 0)
        convert = str(params.get("convert") or "USD").upper()
        targets = [item.strip().upper() for item in convert.split(",") if item.strip()]
        assets = as_asset_list(self._filter_quotes_fixture({"data": [], "status": {}}, params).get("data"))
        # Re-run selection against combined snapshots.
        combined = as_asset_list(_read_json(fixtures_dir() / "v3_cryptocurrency_quotes_latest.json").get("data"))
        combined.extend(self._listings_snapshot_assets())
        matches = _select_by_identifiers(combined, params)
        if not matches:
            raise CmcApiError(
                "No fixture price available for this conversion. "
                "The snapshot only covers assets captured in quotes/listings, and only USD."
            )
        source = matches[0]
        source_quote = pick_quote(source, "USD") or {}
        source_price = source_quote.get("price")
        if source_price is None:
            raise CmcApiError(f"Fixture snapshot has no USD price for {source.get('symbol')}.")

        quote_obj: dict[str, Any] = {}
        for target in targets:
            if target == "USD":
                quote_obj[target] = {
                    "price": float(source_price) * amount,
                    "last_updated": source_quote.get("last_updated") or source.get("last_updated"),
                }
            elif target == str(source.get("symbol") or "").upper():
                quote_obj[target] = {
                    "price": amount,
                    "last_updated": source.get("last_updated"),
                }
            else:
                dest_matches = _select_by_identifiers(combined, {"symbol": target})
                dest_quote = pick_quote(dest_matches[0], "USD") if dest_matches else None
                dest_price = dest_quote.get("price") if dest_quote else None
                if dest_price in (None, 0):
                    raise CmcApiError(
                        f"Fixture snapshot cannot convert to {target}. "
                        "Only USD and assets present in the snapshot are supported in fixture mode."
                    )
                quote_obj[target] = {
                    "price": (float(source_price) * amount) / float(dest_price),
                    "last_updated": dest_quote.get("last_updated"),
                }

        captured = (self._manifest.get("files") or {}).get("/v3/cryptocurrency/quotes/latest", {})
        return {
            "status": {
                "timestamp": captured.get("captured_at_utc"),
                "error_code": 0,
                "error_message": None,
                "elapsed": 0,
                "credit_count": 0,
                "notice": (
                    "FIXTURE DERIVED: this is not a live /v2/tools/price-conversion response. "
                    "The keyless convert call was rate-limited (error 1022) during setup. "
                    "The amount was converted using USD prices from the frozen quotes/listings snapshot."
                ),
            },
            "data": {
                "id": source.get("id"),
                "symbol": source.get("symbol"),
                "name": source.get("name"),
                "amount": amount,
                "last_updated": source.get("last_updated"),
                "quote": quote_obj,
            },
            "_derived_from_fixture": True,
        }

    def _listings_snapshot_assets(self) -> list[dict[str, Any]]:
        assets: list[dict[str, Any]] = []
        seen: set[Any] = set()
        snapshots = self._manifest.get("listings_snapshots") or {}
        files = [spec.get("file") for spec in snapshots.values()]
        files.append("v3_cryptocurrency_listings_latest.json")
        for name in files:
            if not name:
                continue
            path = fixtures_dir() / name
            if not path.is_file():
                continue
            for item in as_asset_list(_read_json(path).get("data")):
                key = item.get("id")
                if key in seen:
                    continue
                seen.add(key)
                assets.append(item)
        return assets

    def _load_manifest(self) -> dict[str, Any]:
        path = fixtures_dir() / "manifest.json"
        if not path.is_file():
            return {}
        return _read_json(path)

    def _capture_meta(self, path: str) -> dict[str, Any]:
        if self.mode is not DataMode.FIXTURES:
            return {}
        if path == "/v2/tools/price-conversion":
            return {
                "fixture": True,
                "derived": True,
                "disclaimer": (
                    "Fixture conversion derived from a frozen keyless snapshot; "
                    "not a live /v2/tools/price-conversion response, and not a live price."
                ),
            }
        entry = (self._manifest.get("files") or {}).get(path) or {}
        return {
            "fixture": True,
            "captured_at_utc": entry.get("captured_at_utc"),
            "disclaimer": (
                "FIXTURE SNAPSHOT — not live market data. "
                f"Captured from the Keyless Public API at {entry.get('captured_at_utc') or 'unknown time'}."
            ),
        }


def _is_single_convert_plan_limit(exc: CmcApiError) -> bool:
    """Basic-plan conversions may only take one `convert` currency per request."""
    message = str(exc).lower()
    return exc.status_code == 400 and "limited to 1 convert" in message


def _merge_conversion_payloads(parts: list[dict[str, Any]], targets: list[str]) -> dict[str, Any]:
    """Compose one price-conversion payload from successful single-convert calls."""
    first = parts[0]
    merged = dict(first)
    status = dict(first.get("status") or {})
    status["credit_count"] = sum(int((part.get("status") or {}).get("credit_count") or 0) for part in parts)
    status["notice"] = (
        "The authenticated Pro plan rejected multiple convert currencies in one call "
        "(HTTP 400, 'Your plan is limited to 1 convert options'). "
        "This result was composed from one successful single-convert request per target: "
        + ", ".join(targets) + "."
    )
    merged["status"] = status

    def _data_row(payload: dict[str, Any]) -> dict[str, Any]:
        data = payload.get("data") or {}
        if isinstance(data, list):
            return data[0] if data else {}
        return data if isinstance(data, dict) else {}

    base_row = dict(_data_row(first))
    quote = dict(base_row.get("quote") or {})
    for part, target in zip(parts, targets):
        row = _data_row(part)
        part_quote = row.get("quote") or {}
        if isinstance(part_quote, dict):
            if target in part_quote:
                quote[target] = part_quote[target]
            else:
                quote.update(part_quote)
    base_row["quote"] = quote
    # Preserve v2-by-symbol list shape when the first call used it.
    if isinstance(first.get("data"), list):
        rest = list(first.get("data") or [])
        rest[0] = base_row
        merged["data"] = rest
    else:
        merged["data"] = base_row
    first_meta = dict(first.get("_meta") or {})
    first_meta["single_convert_fallback"] = True
    first_meta["fallback_targets"] = targets
    first_meta["disclaimer"] = status["notice"]
    merged["_meta"] = first_meta
    merged["_single_convert_fallback"] = True
    return merged


def _clean_params(params: dict[str, Any]) -> dict[str, Any]:
    clean: dict[str, Any] = {}
    for key, value in params.items():
        if value is None or value == "":
            continue
        clean[key] = value
    return clean


def _read_json(path: Any) -> dict[str, Any]:
    return json.loads(path.read_text())


def _csv_upper(value: str | None) -> set[str]:
    if not value:
        return set()
    return {item.strip().upper() for item in str(value).split(",") if item.strip()}


def _csv_raw(value: str | None) -> set[str]:
    if not value:
        return set()
    return {item.strip() for item in str(value).split(",") if item.strip()}


def _select_by_identifiers(assets: list[dict[str, Any]], params: dict[str, Any]) -> list[dict[str, Any]]:
    symbols = _csv_upper(params.get("symbol"))
    slugs = {item.lower() for item in _csv_raw(params.get("slug"))}
    ids = _csv_raw(params.get("id"))
    selected: list[dict[str, Any]] = []
    for asset in assets:
        if symbols and str(asset.get("symbol") or "").upper() in symbols:
            selected.append(asset)
        elif slugs and str(asset.get("slug") or "").lower() in slugs:
            selected.append(asset)
        elif ids and str(asset.get("id") or "") in ids:
            selected.append(asset)
    return selected


def _passes_listing_filters(asset: dict[str, Any], params: dict[str, Any], convert: str) -> bool:
    quote = pick_quote(asset, convert) or {}
    tag = str(params.get("tag") or "").strip().lower()
    if tag and tag not in {"all", ""}:
        slugs = {item.lower() for item in tag_slugs(asset.get("tags"))}
        if tag not in slugs:
            return False
    checks = [
        ("price_min", quote.get("price"), False),
        ("price_max", quote.get("price"), True),
        ("market_cap_min", quote.get("market_cap"), False),
        ("market_cap_max", quote.get("market_cap"), True),
        ("volume_24h_min", quote.get("volume_24h"), False),
        ("volume_24h_max", quote.get("volume_24h"), True),
        ("percent_change_24h_min", quote.get("percent_change_24h"), False),
        ("percent_change_24h_max", quote.get("percent_change_24h"), True),
    ]
    for key, actual, is_max in checks:
        raw = params.get(key)
        if raw in (None, ""):
            continue
        if actual is None:
            return False
        threshold = float(raw)
        if is_max and float(actual) > threshold:
            return False
        if not is_max and float(actual) < threshold:
            return False
    return True


def _sort_value(asset: dict[str, Any], field: str, convert: str) -> float | str:
    quote = pick_quote(asset, convert) or {}
    quote_fields = {
        "price",
        "volume_24h",
        "volume_7d",
        "volume_30d",
        "percent_change_1h",
        "percent_change_24h",
        "percent_change_7d",
        "market_cap",
        "market_cap_by_total_supply",
    }
    if field in {"name", "symbol"}:
        return str(asset.get(field) or "").lower()
    if field == "date_added":
        return str(asset.get("date_added") or "")
    if field in {"circulating_supply", "total_supply", "max_supply", "num_market_pairs", "cmc_rank"}:
        value = asset.get(field)
        return float(value) if value is not None else float("-inf")
    if field in quote_fields or field in {"market_cap_strict"}:
        key = "market_cap" if field == "market_cap_strict" else field
        value = quote.get(key)
        return float(value) if value is not None else float("-inf")
    value = asset.get(field, quote.get(field))
    if isinstance(value, (int, float)):
        return float(value)
    return float("-inf")
