from opentelemetry import metrics
from opentelemetry.sdk.metrics import MeterProvider

# Set up simple metrics provider (in memory for now, could export to Prometheus/OTLP)
metrics.set_meter_provider(MeterProvider())
meter = metrics.get_meter("gochannel_ai_gateway")

# Define metrics
request_counter = meter.create_counter(
    "llm_requests_total",
    description="Total number of LLM requests"
)

latency_histogram = meter.create_histogram(
    "llm_request_latency",
    description="Latency of LLM requests in ms",
    unit="ms"
)

token_counter = meter.create_counter(
    "llm_tokens_total",
    description="Total tokens processed"
)

error_counter = meter.create_counter(
    "llm_errors_total",
    description="Total LLM errors"
)

def record_request(tenant_id: str, channel_chatbot_id: str, model: str):
    request_counter.add(1, {"tenant_id": tenant_id, "channel_chatbot_id": channel_chatbot_id, "model": model})

def record_latency(tenant_id: str, channel_chatbot_id: str, model: str, latency_ms: int):
    latency_histogram.record(latency_ms, {"tenant_id": tenant_id, "channel_chatbot_id": channel_chatbot_id, "model": model})

def record_tokens(tenant_id: str, channel_chatbot_id: str, model: str, tokens: int):
    token_counter.add(tokens, {"tenant_id": tenant_id, "channel_chatbot_id": channel_chatbot_id, "model": model})

def record_error(tenant_id: str, channel_chatbot_id: str, model: str, error_type: str):
    error_counter.add(1, {"tenant_id": tenant_id, "channel_chatbot_id": channel_chatbot_id, "model": model, "error_type": error_type})
