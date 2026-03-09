class GatewayException(Exception):
    def __init__(self, message: str, error_type: str, provider: str = None, retryable: bool = False):
        self.message = message
        self.error_type = error_type
        self.provider = provider
        self.retryable = retryable
        super().__init__(message)
        
    def to_dict(self):
        return {
            "error_type": self.error_type,
            "message": self.message,
            "provider": self.provider,
            "retryable": self.retryable
        }

class AuthenticationError(GatewayException):
    def __init__(self, message: str, provider: str = None):
        super().__init__(message, "AuthenticationError", provider, retryable=False)

class RateLimitError(GatewayException):
    def __init__(self, message: str, provider: str = None):
        super().__init__(message, "RateLimitError", provider, retryable=True)

class TimeoutError(GatewayException):
    def __init__(self, message: str, provider: str = None):
        super().__init__(message, "TimeoutError", provider, retryable=True)

class ProviderUnavailableError(GatewayException):
    def __init__(self, message: str, provider: str = None):
        super().__init__(message, "ProviderUnavailableError", provider, retryable=True)
