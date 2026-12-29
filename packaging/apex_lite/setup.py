from pathlib import Path

from setuptools import find_packages, setup

root = Path(__file__).resolve().parent
setup(
    name="apex_lite",
    version=(root / "VERSION").read_text().strip(),
    description="Standalone APEX commissioning command sources",
    python_requires=">=3.10",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/apex_lite"]),
        ("share/apex_lite", ["package.xml", "VERSION", "RELEASE.json"]),
    ],
    entry_points={
        "console_scripts": [
            "autonomous=apex.lite.autonomous:main",
            "sid=apex.lite.sid:main",
            "manual=apex.lite.manual:main",
            "export_sid=apex.lite.export_sid:main",
        ],
    },
)
