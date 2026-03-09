from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.resources import Resource
from functools import wraps
import uuid

# Setup tracing
resource = Resource.create({"service.name": "gochannel_ai_gateway"})
trace.set_tracer_provider(TracerProvider(resource=resource))
tracer = trace.get_tracer("gochannel_ai_gateway")

def start_trace(name: str):
    """Start a manual trace matching the typical FastAPI/Opentelemetry usage"""
    # For now, simply generating UUID matching the log/db schema
    return str(uuid.uuid4())

# simple decorator
def traced(name: str):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            with tracer.start_as_current_span(name) as span:
                result = func(*args, **kwargs)
            return result
        return wrapper
    return decorator
