# TCTerm

![Screenshot](./screenshot.png)

TCTerm (That Composite Terminal) is a lightweight serial‑terminal application built with **PyQt6**.  
It provides a graphical interface for receiving data from a
serial port, featuring keyword highlighting, clickable keyword counters, and
customizable UI.

## Installation

### Arch Linux

TCTerm is available on the AUR as the package **tcterm**. 

(Optional) Install `yay` if you don't already have it
```bash
sudo pacman -S base-devel git yay
```
Install `tcterm`:
```bash
yay -S tcterm
```

## Building
### Prerequisites

- Python 3.10+ (recommended: 3.12)
- `pip` package manager
- Virtual environment tool (`venv`, `conda`, or similar)

```shell script
python -m venv .venv
source .venv/bin/activate
```

1. Clone the repository:

```shell script
git clone https://github.com/<your‑repo>/TCTerm.git
cd TCTerm
```

2. Install the required packages:

```shell script
pip install -r requirements.txt
```

3. Build a standalone executable with PyInstaller:

```shell script
pyinstaller TCTerm.spec
```

4. After building with PyInstaller, run:

```shell script
dist/TCTerm
```

## Contributing

Feel free to open issues or pull requests.  
Please follow the existing coding style and add tests for new features.

---