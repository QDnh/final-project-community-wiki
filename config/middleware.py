from django.contrib.messages import get_messages
from django.template.loader import render_to_string


class HtmxMessagesMiddleware:
    """Append pending Django messages to successful HTMX responses.

    The messages are rendered as toasts inside an out-of-band swap, so HTMX adds
    them to the page's toast container even though the main swap targets
    something else. Full page loads show messages through base.html instead.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if (
            request.headers.get("HX-Request") == "true"
            and 200 <= response.status_code < 300
            and response.get("Content-Type", "").startswith("text/html")
            and not response.streaming
        ):
            messages = list(get_messages(request))
            if messages:
                toasts = render_to_string("toasts.html", {"messages": messages, "oob": True})
                response.content += toasts.encode(response.charset)
        return response
