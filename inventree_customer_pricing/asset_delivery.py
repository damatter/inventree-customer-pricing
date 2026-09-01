"""Direct delivery for the compiled Part Pricing browser bundle."""

from pathlib import Path


def package_asset(request, filename: str):
    """Serve allow-listed package assets without Django collectstatic."""

    from django.http import Http404, HttpResponse

    del request
    content_types = {
        "Panel.js": "text/javascript; charset=utf-8",
        "Panel.js.map": "application/json; charset=utf-8",
    }
    if filename not in content_types:
        raise Http404("Asset not found")

    asset_path = Path(__file__).parent / "assets" / filename
    if not asset_path.is_file():
        raise Http404("Asset not found")

    response = HttpResponse(
        asset_path.read_bytes(),
        content_type=content_types[filename],
    )
    response["Cache-Control"] = "public, max-age=300"
    return response
