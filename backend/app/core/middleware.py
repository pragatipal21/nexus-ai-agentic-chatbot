from fastapi import Request
from fastapi.responses import JSONResponse
import time

class RateLimitMiddleware:
    def __init__(self, app):
        self.app = app
        self.rate_limit_records = {}
        self.LIMIT = 100 # max requests
        self.WINDOW = 60 # seconds

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        request = Request(scope, receive)
        client_ip = request.client.host
        
        current_time = time.time()
        
        if client_ip not in self.rate_limit_records:
            self.rate_limit_records[client_ip] = []
            
        # Clear old requests
        self.rate_limit_records[client_ip] = [
            req_time for req_time in self.rate_limit_records[client_ip]
            if current_time - req_time < self.WINDOW
        ]
        
        if len(self.rate_limit_records[client_ip]) >= self.LIMIT:
            response = JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Try again later."}
            )
            return await response(scope, receive, send)
            
        self.rate_limit_records[client_ip].append(current_time)
        return await self.app(scope, receive, send)
