"""gets a photo ready to be read. takes the shadow off, smooths the grain and makes it bigger."""
import pytesseract
from PIL import Image, ImageChops, ImageFilter


def clean(photo):
    grey = photo.convert("L")
    smooth = grey.filter(ImageFilter.MedianFilter(3))
    paper = smooth.resize((grey.width // 8, grey.height // 8)).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(4)).resize(grey.size)
    flat = ImageChops.invert(ImageChops.subtract(paper, smooth))  # how much darker than the paper around it
    flat = flat.point(lambda v: max(0, min(255, int((v - 90) * 255 / 130))))
    return flat.resize((flat.width * 2, flat.height * 2), Image.LANCZOS)


def words(photo):
    return pytesseract.image_to_string(clean(photo), config="--psm 6 -c preserve_interword_spaces=1")
