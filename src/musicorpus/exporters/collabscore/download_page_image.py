"""Fetches a page image from the Gallica IIIF image server."""

import time
from pathlib import Path

import cv2
import numpy as np
import requests

from .input_collabscore_folder import InputPage

ATTEMPTS = 4
"""How many times a download is tried before the page is given up on."""

TIMEOUT_SECONDS = 120

MAX_ASPECT_RATIO_ERROR = 0.01
"""How much the aspect ratio of the image served may differ from that of the
canvas, for the image to be taken as the whole canvas, scaled."""


def download_page_image(page: InputPage, cache_folder: Path | None) -> bytes:
    """The JPEG bytes of the whole page, exactly as the IIIF server sends them.

    The URL is the full image the IIIF image service of the canvas serves,
    `.../full/max/0/default.jpg`. The server does not honour `max` as the
    canvas size: it serves half of it, a canvas of 4577 by 6174 pixels as
    2288 by 3087. That is the image exported, unaltered.

    With a `cache_folder`, an image already there is read from it and a new
    one is stored in it, so that repeated exports do not download every page
    every time.
    """
    cache_path = cache_folder / f"{page.name}.jpg" if cache_folder is not None else None
    if cache_path is not None and cache_path.exists():
        return cache_path.read_bytes()

    content = _download(page.image_url)
    _check_image(content, page)

    if cache_path is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_bytes(content)
    return content


def _download(url: str) -> bytes:
    for attempt in range(1, ATTEMPTS + 1):
        try:
            response = requests.get(url, timeout=TIMEOUT_SECONDS)
            if response.status_code == 200:
                return response.content
            problem = f"HTTP status code {response.status_code}"
        except requests.RequestException as exception:
            problem = repr(exception)
        if attempt < ATTEMPTS:
            time.sleep(5 * attempt)
    raise Exception(f"Downloading {url} failed {ATTEMPTS} times, the last with: {problem}")


def _check_image(content: bytes, page: InputPage) -> None:
    """Fails unless the bytes are a JPEG image of the shape of the canvas."""
    if not content.startswith(b"\xff\xd8"):
        raise Exception(f"The IIIF server did not send a JPEG image for {page.image_url}")

    image = cv2.imdecode(np.frombuffer(content, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    if image is None:
        raise Exception(f"The image downloaded for {page.name} cannot be decoded")

    height, width = image.shape[:2]
    image_ratio = width / height
    canvas_ratio = page.canvas_width / page.canvas_height
    if abs(image_ratio / canvas_ratio - 1) > MAX_ASPECT_RATIO_ERROR:
        raise Exception(
            f"The image of {page.name} is {width}x{height}, which is not the shape "
            + f"of its {page.canvas_width}x{page.canvas_height} canvas"
        )
