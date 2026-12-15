import redis
from rest_framework.renderers import BaseRenderer


redis_client = redis.Redis(host="redis", port=6379, db=0, decode_responses=True)


class EventStreamRenderer(BaseRenderer):
    media_type = "text/event-stream"
    format = "event-stream"
    charset = None
    render_style = "binary"

    def render(self, data, accepted_media_type=None, renderer_context=None):
        return data
