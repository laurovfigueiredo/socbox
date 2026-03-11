from setuptools import setup, find_packages

setup(
    name="socbox",
    version="1.0.0",
    description="Unified Security Operations Center Platform",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="SOCBox Community",
    url="https://github.com/yourusername/socbox",
    license="MIT",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    python_requires=">=3.10",
    install_requires=[
        "fastapi>=0.104.0",
        "uvicorn[standard]>=0.24.0",
        "sqlalchemy>=2.0.0",
        "aiosqlite>=0.19.0",
        "pydantic-settings>=2.0.0",
        "pyyaml>=6.0.0",
        "aiofiles>=23.0.0",
        "aiohttp>=3.9.0",
        "python-multipart>=0.0.6",
        "jinja2>=3.1.0",
    ],
    entry_points={
        "console_scripts": [
            "socbox-server=socbox.main:run",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Web Environment",
        "Intended Audience :: System Administrators",
        "License :: OSI Approved :: MIT License",
        "Operating System :: POSIX :: Linux",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Security",
        "Topic :: System :: Monitoring",
        "Topic :: System :: Logging",
    ],
    package_data={
        "socbox": ["*.py", "api/*.py", "parsers/*.py", "integrations/*.py"],
    },
)
