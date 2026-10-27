import os
from pathlib import Path

import imageio.v2 as imageio
import psutil
from PIL import Image


class GifGenerator:
    def __init__(self, input_folder: str, output_gif: str, duration: int = 200):
        self.input_folder = input_folder
        self.output_gif = output_gif
        self.duration = duration
    
    def create_gif(self):
        """Generate a GIF from ordered PNG frames."""

        folder = Path(self.input_folder)

        image_files = sorted(folder.glob("*.png"))

        if not image_files:
            raise ValueError("No image files found.")

        images = []

        for file in image_files:
            with Image.open(file) as source:
                image = source.convert("RGBA")

            background = Image.new(
                "RGBA",
                image.size,
                (34, 34, 34, 255),
            )

            composited = Image.alpha_composite(
                background,
                image,
            )

            images.append(
                composited.convert("RGB")
            )

        size = images[0].size

        images = [
            image.resize(size)
            if image.size != size
            else image
            for image in images
        ]

        durations = [self.duration] * len(images)

        durations[0] = self.duration * 5
        durations[-1] = self.duration * 5

        try:
            images[0].save(
                self.output_gif,
                save_all=True,
                append_images=images[1:],
                duration=durations,
                loop=0,
            )
        finally:
            for image in images:
                image.close()

    def memory_used():
        import os
        process = psutil.Process(os.getpid())
        print(f"Memory used: {process.memory_info().rss / 1024 ** 2:.2f} MB")

    def create_gif_streamed(self, input_folder, output_gif, duration=0.2):
        image_files = sorted([
            os.path.join(input_folder, f)
            for f in os.listdir(input_folder)
            if f.lower().endswith(('.png', '.jpg', '.jpeg'))
        ])

        with imageio.get_writer(output_gif, mode='I', duration=duration) as writer:
            for idx, filename in enumerate(image_files):
                print(f"Loading {filename}")
                image = imageio.imread(filename)  # load
                writer.append_data(image)        # write
                del image                         # force delete reference
                if idx % 10 == 0:                 # monitor memory every 10 images
                    self.memory_used()

    def get_folder_size(path):
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(path):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                # Skip broken symlinks
                if os.path.isfile(fp):
                    total_size += os.path.getsize(fp)
        return total_size

    #create_gif_streamed(
    #    input_folder='./plots/us', 
    #    output_gif='./gifs/us_5.gif'
    #)
