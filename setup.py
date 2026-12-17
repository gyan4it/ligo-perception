from pathlib import Path

from setuptools import find_packages, setup

ROOT = Path(__file__).resolve().parent
long_description = (ROOT / "README.md").read_text(encoding="utf-8")

setup(
    name="ligo-perception",
    version="1.0.4",
    author="LiGeo Perception",
    license="MIT",
    description="Text-only AI vision engine for rendered visual evidence",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/gyan4it/ligo-perception",
    packages=find_packages(exclude=["tests", "tests.*", "out", "out.*"]),
    include_package_data=True,
    install_requires=[
        "Pillow>=9.0.0",
        "numpy>=1.24.0",
    ],
    extras_require={
        "browser": ["websocket-client>=1.0.0"],
        "cv": ["opencv-python>=4.5.0"],
        "pdf": ["PyMuPDF>=1.23.0", "pytesseract>=0.3.10"],
        "all": [
            "websocket-client>=1.0.0",
            "opencv-python>=4.5.0",
            "PyMuPDF>=1.23.0",
            "pytesseract>=0.3.10",
        ],
    },
    entry_points={
        "console_scripts": [
            "ligo=ligo_perception.cli:main",
            "ligo-perception=ligo_perception.cli:main",
        ],
    },
    python_requires=">=3.9",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Intended Audience :: Developers",
        "Topic :: Scientific/Engineering :: Image Processing",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
)
