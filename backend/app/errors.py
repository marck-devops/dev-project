class APIError(Exception):
    """Raise from a route to return {"error": message} with the given HTTP status."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status
