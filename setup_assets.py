from pathlib import Path
from PIL import Image

Path("app/assets/sample_data").mkdir(parents=True, exist_ok=True)
Image.new("RGB", (512, 512), "#7CB7FF").save("app/assets/icon.png")
Image.new("RGB", (512, 512), "#101826").save("app/assets/presplash.png")
rows = ["gdp,cons"] + [f"{100 + i * 1.5 + i % 4},{70 + i * 1.1 + i % 3}" for i in range(60)]
Path("app/assets/sample_data/macro_sample.csv").write_text("\n".join(rows))
print("Assets created")
