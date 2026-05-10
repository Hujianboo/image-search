# image-search

`image-search` is a local CLI for searching images in the current directory.

The default workflow is directory-first: enter a folder that contains images, run `image-search index`, then search or open the local admin console. The index is stored beside the images in a SQLite file named `.image-search.db`.

## Install

```bash
uv sync
```

The base CLI installs Typer, FastAPI, Jinja2 and Uvicorn. The default semantic provider is Chinese-CLIP:

```toml
[embedding]
provider = "chinese_clip"
model = "OFA-Sys/chinese-clip-vit-base-patch16"
device = "auto"
```

Chinese-CLIP is intentionally an optional extra because it downloads model and ML runtime dependencies:

```bash
uv sync --extra chinese-clip
```

First use may download several hundred MB of model/cache data, depending on the local Python and PyTorch environment. Use the lightweight metadata fallback for quick testing:

```bash
uv run image-search index --provider metadata --model metadata-ngram-v1
uv run image-search search "海边" --provider metadata --model metadata-ngram-v1
```

## Usage

Put images directly in the current directory. By default, only direct files are scanned; subdirectories are ignored.

Supported extensions: `.jpg`, `.jpeg`, `.png`, `.webp`, `.gif`, `.bmp`, `.avif`, `.svg`.

Optional labels can be provided in `image_names.csv`:

```csv
path,name,tags
summer-beach.jpg,夏天海边,旅行 海浪 沙滩
retro-camera.png,复古相机,摄影 黑色 镜头
```

Create an index:

```bash
uv run image-search index
```

Search from the terminal:

```bash
uv run image-search search "海边"
```

Open a browser result page for a search:

```bash
uv run image-search search "海边" --open
```

Browse index records in the terminal:

```bash
uv run image-search browse --limit 20
```

Inspect the current directory:

```bash
uv run image-search doctor
```

Start the local server-rendered console:

```bash
uv run image-search serve
```

Open <http://127.0.0.1:8000>.

## Config

Create a local config file:

```bash
uv run image-search config init
```

Show resolved paths and provider settings:

```bash
uv run image-search config show
```

List registered embedding providers:

```bash
uv run image-search config providers
```

The default database is the current directory's `.image-search.db`. Relative config paths are resolved from the config file directory.
