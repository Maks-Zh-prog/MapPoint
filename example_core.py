"""Small self-contained example. No map download or desktop application required."""
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw
import MapPointCore as mp


def main():
    directory = Path(tempfile.mkdtemp(prefix="MapPoint-example-", dir=".")).resolve()
    source = directory / "map.png"
    image = Image.new("RGBA", (400, 240), "#bce2ef")
    draw = ImageDraw.Draw(image)
    draw.polygon([(36, 40), (260, 20), (350, 155), (160, 205), (30, 170)],
                 fill="#eaba72", outline="#181d21", width=3)
    draw.rectangle((140, 80, 175, 115), fill="#bce2ef")
    image.save(source)

    region = mp.select_file(source, 80, 100, spacing=20)
    rings = mp.extract_contour_points(region.contours, 0)
    print("Rings:", len(rings), "Vertices:", sum(map(len, rings)))
    for suffix in ("svg", "json", "js", "html"):
        mp.save(region, directory / ("region." + suffix))
    whole = mp.vectorize_file(source)
    print("Region at (80, 100):", mp.pick(whole, 80, 100))
    mp.save(whole, directory / "all.html")
    print(directory)


if __name__ == "__main__":
    main()
