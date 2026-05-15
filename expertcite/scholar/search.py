"""
Scholarly + httpx: 官方 ProxyGenerator 仍使用 httpx.Client(proxies=...)，
自 httpx 0.28 起已移除该参数（见 https://github.com/scholarly-python-package/scholarly/issues/561 ）。
在导入 scholarly 之前，将 httpx.Client 替换为兼容子类，把 proxies 映射为 proxy=。
备选：pip install 'httpx>=0.27.2,<0.28' 使用未改 API 的 httpx。
"""
from __future__ import annotations

import os
import typing

import httpx

# 在 scholarly 加载其 _proxy_generator 之前完成补丁（该模块内 `httpx.Client(...)` 运行时解析）
_HTTPSX_CLIENT_ORIG: type[httpx.Client] = httpx.Client
_scholarly_httpx_proxy_patch_done = False


def _httpx_version_tuple() -> tuple[int, ...]:
    v = getattr(httpx, "__version__", "0")
    out: list[int] = []
    for part in v.split("."):
        num = ""
        for c in part:
            if c.isdigit():
                num += c
            else:
                break
        if num:
            out.append(int(num))
        else:
            out.append(0)
    return tuple(out)


def _apply_scholarly_httpx028_proxy_shim() -> None:
    """scholarly 1.7.x 与 httpx>=0.28 不兼容：将 Client(proxies=...) 转为 Client(proxy=)."""
    global _scholarly_httpx_proxy_patch_done
    if _scholarly_httpx_proxy_patch_done:
        return
    if _httpx_version_tuple() < (0, 28):
        _scholarly_httpx_proxy_patch_done = True
        return

    class _ScholarlyHttpxClient(_HTTPSX_CLIENT_ORIG):
        def __init__(self, **kwargs: typing.Any) -> None:
            proxies = kwargs.pop("proxies", None)
            if proxies:
                url = proxies.get("https://") or proxies.get("http://")
                if url:
                    kwargs.setdefault("proxy", url)
            super().__init__(**kwargs)

    httpx.Client = _ScholarlyHttpxClient  # type: ignore[misc, assignment]
    _scholarly_httpx_proxy_patch_done = True


_apply_scholarly_httpx028_proxy_shim()

from scholarly import ProxyGenerator  # noqa: E402
from scholarly import scholarly  # noqa: E402

from expertcite.scholar.common import PaperInfo  # noqa: E402

SCHOLAR_PROXY = {
    "http": "http://127.0.0.1:7893",
    "https": "http://127.0.0.1:7893",
}

# 设为 True 或环境变量 EXPERTCITE_SCHOLAR_PROXY=1 时，getinfo 等可在启动时调用 set_proxy()
USE_PROXY = os.environ.get("EXPERTCITE_SCHOLAR_PROXY", "0").strip().lower() in (
    "1",
    "true",
    "yes",
)


def search_scholar(info: PaperInfo) -> None:
    """
    search google scholar by paper title, get the first result
    """
    result: dict = scholarly.search_single_pub(info.Title)
    if result is not None:
        bib = result.get("bib") or {}
        info.Authors = bib.get("author", info.Authors or "")
        info.Abstract = bib.get("abstract", info.Abstract or "")
        info.AuthorIDs = result.get("author_id") or []
        info.URL = result.get("pub_url", info.URL or "")
        info.PDF = result.get("eprint_url", "") or info.PDF or ""
        nc = result.get("num_citations")
        if nc is not None:
            try:
                info.ScholarCitationCount = int(nc)
            except (TypeError, ValueError):
                pass
        if not info.Year and bib.get("pub_year"):
            info.Year = str(bib["pub_year"])
        if not info.Publication and bib.get("venue"):
            info.Publication = bib["venue"]


def set_proxy(
    http: str | None = None,
    https: str | None = None,
    *,
    force: bool = False,
) -> bool:
    """
    使用 scholarly.ProxyGenerator().SingleProxy 配置代理。

    仅当 USE_PROXY 为 True（环境变量 EXPERTCITE_SCHOLAR_PROXY=1）或 force=True 时执行。
    返回是否 scholarly 报告代理可用（含对 httpbin 的探测）。
    """
    if not USE_PROXY and not force:
        return False
    http_proxy = http or SCHOLAR_PROXY["http"]
    https_proxy = https or SCHOLAR_PROXY["https"]
    try:
        proxygenerator = ProxyGenerator()
        ok = proxygenerator.SingleProxy(http=http_proxy, https=https_proxy)
        if ok:
            scholarly.use_proxy(proxygenerator)
        else:
            print(
                "[warn] scholarly 未接受该代理（SingleProxy 返回 False，常见于本机无法访问 httpbin 做探测）。"
                "将仍尝试直连 Scholar。"
            )
        return bool(ok)
    except TypeError as e:
        if "proxies" in str(e):
            print(
                "[warn] 仍出现 httpx proxies 参数错误；请升级 expertcite/scholar/search.py 中的补丁或执行: "
                "pip install 'httpx>=0.27.2,<0.28'"
            )
            return False
        raise
    except Exception as e:
        print(f"[warn] 无法启用 Scholar 代理: {e}")
        return False
