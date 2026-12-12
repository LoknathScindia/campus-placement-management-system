from functools import wraps
from urllib.parse import urljoin, urlparse

from flask import abort, request
from flask_login import current_user, login_required


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def is_safe_redirect_url(target):
    host_url = urlparse(request.host_url)
    redirect_url = urlparse(urljoin(request.host_url, target or ""))
    return redirect_url.scheme in ("http", "https") and host_url.netloc == redirect_url.netloc
