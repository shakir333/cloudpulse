import ipaddress
import socket

from pydantic import BaseModel, HttpUrl, field_validator


class MonitorCreate(BaseModel):
    name: str
    url: HttpUrl
    interval: int = 60
    timeout: int = 10
    failure_threshold: int = 3
    enabled: bool = True

    @field_validator("url")
    @classmethod
    def validate_public_url(cls, url):
        hostname = url.host

        if hostname is None:
            raise ValueError("URL must contain a hostname.")

        if hostname.lower() == "localhost":
            raise ValueError("Localhost URLs are not allowed.")

        try:
            addresses = socket.getaddrinfo(hostname, None)
        except socket.gaierror:
            raise ValueError("URL hostname could not be resolved.")

        for address in addresses:
            ip_text = address[4][0].split("%")[0]
            ip = ipaddress.ip_address(ip_text)

            if not ip.is_global:
                raise ValueError(
                    "Monitor URL must resolve to a public IP address."
                )

        return url