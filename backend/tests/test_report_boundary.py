"""Regression guard for the Pillow ImageMath advisory in text-only exports."""

import pytest
from PIL import Image, ImageMath


@pytest.mark.anyio
async def test_report_does_not_decode_images_or_use_image_math(api, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("A report attempted to process image data")

    monkeypatch.setattr(Image, "open", forbidden)
    monkeypatch.setattr(ImageMath, "lambda_eval", forbidden)
    monkeypatch.setattr(ImageMath, "unsafe_eval", forbidden)
    api.headers["X-Workspace"] = "demo"
    assert (await api.post("demo", json={})).status_code == 200
    assert (await api.post("reports/pdf", json={"image": "synthetic"})).status_code == 422
    response = await api.post("reports/pdf", json={})
    assert response.status_code == 200 and response.content.startswith(b"%PDF")
