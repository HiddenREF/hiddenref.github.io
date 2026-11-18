# Hidden REF Research & Evidence website

This repository contains the source for the Hidden REF research and
evidence website.

The website is built using MkDocs Material. Analysis outputs are
generated using Python from results held in other Hidden REF
repositories.

Currently included:

- REF2021 Portfolios
- NTO vs TO relative scoring


## Requirements

- Python 3.11 or later
- Git


## Set up locally

Clone the repository:

```bash
git clone https://github.com/HiddenREF/hiddenref.github.io.git
cd hiddenref.github.io
```

## Crate Python virtual environment and run the code

### On macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### On Windows:
```bash
.venv\Scripts\Activate.ps1
```
If you get an error about the Execution Policy, change it by typing:

```bash
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
```
and again run the activation command:
```bash
.venv\Scripts\Activate.ps1
```

## Install Python dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Run the build (if scripts changed):

```bash
python scripts/build_all.py
```

## Run the website locally:
```bash
mkdocs serve
```

Then open your browser with the address:

```bash
http://127.0.0.1:8000/
```

When Markdown or .css files are changed, you can see the changes automatically. To stop the server running, press ```Ctrl+C```

### Repository structure:

```
docs/
    assets/          Website images and CSS
    downloads/       Generated downloadable datasets
    includes/        Generated statistics
    interactive/     Generated interactive charts and tables
    results/         Analysis pages

scripts/
    build_all.py
    build_portfolios.py
    build_nto_beeswarm.py

mkdocs.yml           MkDocs site configuration
requirements.txt     Python environment
```

DO NOT manually edit files in 

```
docs/includes/
docs/interactive/
docs/downloads/
```

These are automatically generated. To change them, you need to edit one of the files in scripts/.
