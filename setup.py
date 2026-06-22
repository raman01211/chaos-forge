from setuptools import find_packages, setup

setup(
    name="chaos-forge",
    version="0.1.0",
    description="Enterprise chaos engineering platform for Kubernetes",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "pydantic>=2.0",
        "typer>=0.9",
        "rich>=13.0",
        "pyyaml>=6.0",
    ],
    extras_require={
        "scheduler": ["croniter>=1.3"],
        "all": ["croniter>=1.3", "kubernetes>=27.0"],
    },
    entry_points={
        "console_scripts": [
            "chaosforge=chaosforge.cli:app",
        ],
    },
)
