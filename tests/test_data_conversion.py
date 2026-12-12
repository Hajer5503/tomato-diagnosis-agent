"""Unit tests for the data conversion logic. No dataset needed: runs anywhere, including CI."""

import pytest

from tomato_agent.data.download_plantdoc import safe_filename
from tomato_agent.data.prepare_dataset import csv_box_to_yolo

# ---------- safe_filename ----------

@pytest.mark.parametrize(
    "raw, expected",
    [
        ("leaf.jpg", "leaf.jpg"),                                          # normal name: unchanged
        ("1421_0.jpeg?itok=FMtmgePj.jpg", "1421_0.jpeg_itok=FMtmgePj.jpg"),
        ('a<b>c:d"e|f?g*h.jpg', "a_b_c_d_e_f_g_h.jpg"),                    # every forbidden char
    ],
)
def test_safe_filename(raw, expected):
    assert safe_filename(raw) == expected


# ---------- csv_box_to_yolo ----------

def make_row(xmin, ymin, xmax, ymax, width=100, height=100):
    """Build a fake PlantDoc CSV row (values are strings, like csv.DictReader gives)."""
    return {"width": str(width), "height": str(height),
            "xmin": str(xmin), "ymin": str(ymin), "xmax": str(xmax), "ymax": str(ymax)}


def test_box_in_the_middle():
    # box from (25,25) to (75,75) in a 100x100 image -> centre 0.5, size 0.5
    assert csv_box_to_yolo(make_row(25, 25, 75, 75), 100, 100) == pytest.approx((0.5, 0.5, 0.5, 0.5))


def test_non_square_image():
    # 200x100 image, box (0,0)-(100,50) -> cx=50/200, cy=25/100, w=100/200, h=50/100
    result = csv_box_to_yolo(make_row(0, 0, 100, 50, 200, 100), 200, 100)
    assert result == pytest.approx((0.25, 0.25, 0.5, 0.5))


def test_wrong_size_in_csv_is_rescaled():
    # CSV says 100x100 but the real image is 200x200: the box must scale with it,
    # so the normalised result stays the same.
    result = csv_box_to_yolo(make_row(25, 25, 75, 75, 100, 100), 200, 200)
    assert result == pytest.approx((0.5, 0.5, 0.5, 0.5))


def test_swapped_corners_are_fixed():
    # xmin > xmax in the CSV: should still give a valid box
    assert csv_box_to_yolo(make_row(75, 75, 25, 25), 100, 100) == pytest.approx((0.5, 0.5, 0.5, 0.5))


def test_box_outside_image_is_clipped():
    # box goes from -50 to 150: clipped to the full image
    assert csv_box_to_yolo(make_row(-50, -50, 150, 150), 100, 100) == pytest.approx((0.5, 0.5, 1.0, 1.0))


def test_degenerate_box_is_rejected():
    # 1 pixel wide: annotation error
    assert csv_box_to_yolo(make_row(10, 10, 11, 50), 100, 100) is None
