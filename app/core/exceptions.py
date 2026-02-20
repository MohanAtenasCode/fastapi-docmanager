class CustomException(Exception):
    def __init__(self, message: str, error_code: str):
        self.message = message
        self.error_code = error_code