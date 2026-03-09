import logging
import json
import time

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "timestamp": time.time(),
            "level": record.levelname,
            "message": record.getMessage(),
        }
        
        # Add any extra attributes passed to the logger
        if hasattr(record, "tenant_id"):
            log_record["tenant_id"] = record.tenant_id
        if hasattr(record, "channel_chatbot_id"):
            log_record["channel_chatbot_id"] = record.channel_chatbot_id
        if hasattr(record, "model"):
            log_record["model"] = record.model
        if hasattr(record, "trace_id"):
            log_record["trace_id"] = record.trace_id
        if hasattr(record, "event"):
            log_record["event"] = record.event
        
        return json.dumps(log_record)

def get_logger(name="ai_gateway"):
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JSONFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger

logger = get_logger()
