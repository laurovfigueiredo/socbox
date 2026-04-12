"""Setup script for PentestHub."""

from setuptools import setup, find_packages

setup(
    name="pentesthub",
    version="1.0.0",
    description="Automated Web Pentesting Platform for Kali Linux",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    author="PentestHub Team",
    license="MIT",
    packages=find_packages(),
    include_package_data=True,
    package_data={
        "pentesthub": [
            "templates/*.html",
            "static/css/*.css",
            "static/js/*.js",
        ],
    },
    install_requires=[
        "flask>=3.0.0",
        "flask-socketio>=5.3.0",
        "gevent>=24.0",
        "gevent-websocket>=0.10.1",
        "jinja2>=3.1.0",
        "weasyprint>=60.0",
        "markdown>=3.5",
        "python-dotenv>=1.0.0",
    ],
    entry_points={
        "console_scripts": [
            "pentesthub=pentesthub.app:main",
        ],
    },
    python_requires=">=3.10",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Information Technology",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Topic :: Security",
    ],
)
