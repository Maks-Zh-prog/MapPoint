from MapPoint.MapPointCore.transform import transform_point, transform_contours


def test_transform_point_translation_and_scale():
    assert transform_point((2, 3), dx=4, dy=-1, scale=2) == (8.0, 5.0)


def test_transform_contours_only_selected_component():
    contours = [
        {"component_id": 1, "points": [(0, 0), (2, 2)]},
        {"component_id": 2, "points": [(1, 1), (3, 3)]},
    ]
    out = transform_contours(contours, dx=5, component_id=1)
    assert out[0]["points"] == [(5.0, 0.0), (7.0, 2.0)]
    assert out[1]["points"] == [(1, 1), (3, 3)]
    assert contours[0]["points"] == [(0, 0), (2, 2)]


def test_transform_origin_and_scale_validation():
    assert transform_point((4, 6), scale=0.5, origin=(2, 2)) == (3.0, 4.0)
    try:
        transform_contours([], scale=0)
    except ValueError:
        pass
    else:
        raise AssertionError("zero scale must be rejected")
