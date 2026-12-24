"""Kaggle Model Proxy for the Streamlit demo. No shared tokens or fallback provider."""
from types import SimpleNamespace

from llm import LLMError


# Budget policy used by the interactive demo, independent of batch runners.
CAP = 8.0
RESERVE = 0.05


def check_room(balance, count, calls):
    day, month = balance["DAILY"], balance["MONTHLY"]
    need = count * RESERVE
    if (
        count < 1
        or day["used"] + need > CAP
        or day["remaining"] < 2 + need
        or month["remaining"] < 2 + need
        or calls + count > 600
    ):
        raise RuntimeError("Quota guard")


def analyze_kaggle(question, engine, token, model):
    # Keep credentials request-local. Importing kaggle.api would authenticate a
    # global client using the local user's saved configuration.
    token = (token or "").strip()
    if not token or any(c.isspace() for c in token):
        raise LLMError("Nhập Kaggle API Token trong Cài đặt. Không dán cả tệp kaggle.json.")
    try:
        from kagglesdk.kaggle_client import KaggleClient
        from kagglesdk.kaggle_env import KaggleEnv
        from kagglesdk.models.types.model_proxy_api_service import (
            ApiCreateDefaultModelProxyTokenRequest, ApiGetModelProxyQuotasRequest,
        )
        from kaggle_it_adapter import Adapter, MODELS, proxy_url, quota
    except ImportError:
        raise LLMError("Chưa đủ thư viện Kaggle. Cài requirements-kaggle.txt để dùng Model Proxy.") from None
    if model not in MODELS:
        raise LLMError("Model không thuộc danh sách Kaggle đã cấu hình.")
    try:
        with KaggleClient(env=KaggleEnv.PROD, api_token=token, user_agent="CS217-Streamlit/1.0") as client:
            service = client.models.model_proxy_api_client
            balances = service.get_model_proxy_quotas(ApiGetModelProxyQuotasRequest())
            budget = quota(SimpleNamespace(benchmarks_quota=lambda: balances))
            try:
                check_room(budget, 1, 0)
            except RuntimeError:
                raise LLMError("Đã chạm ngưỡng dự phòng quota Kaggle. Chưa gửi câu hỏi. Hãy dùng Rule-based.") from None
            access = service.create_default_model_proxy_token(ApiCreateDefaultModelProxyTokenRequest())
            url = proxy_url(access.base_uri)
            if not access.token:
                raise ValueError("Missing model proxy token")
            headers = {"Authorization": "Bearer " + access.token}
    except LLMError:
        raise
    except Exception:
        raise LLMError("Chưa xác minh được quota hoặc quyền Model Proxy. Kiểm tra Kaggle API Token và kết nối. Chưa gửi câu hỏi.") from None
    try:
        return Adapter(model, (url, headers, None)).analyze(question, engine)
    except Exception:
        # Do not surface provider response bodies or request headers.
        raise LLMError("Kaggle Model Proxy chưa trả về phân tích hợp lệ. Kiểm tra model, quota hoặc thử Rule-based. Không tự gửi lại.") from None
