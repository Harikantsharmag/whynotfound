"""Small lists of facts: names that differ, and modules that were removed from Python.

WhyNotFound, by Harikant Sharma.
"""

# What you type after "import" -> what you type after "pip install".
PIP_NAMES = {
    "attr": "attrs", "bs4": "beautifulsoup4", "Crypto": "pycryptodome", "cv2": "opencv-python",
    "dateutil": "python-dateutil", "discord": "discord.py", "docx": "python-docx",
    "dotenv": "python-dotenv", "fitz": "PyMuPDF", "git": "GitPython", "github": "PyGithub",
    "jose": "python-jose", "jwt": "PyJWT", "kafka": "kafka-python", "ldap": "python-ldap",
    "magic": "python-magic", "MySQLdb": "mysqlclient", "nacl": "PyNaCl",
    "OpenSSL": "pyOpenSSL", "PIL": "Pillow", "pkg_resources": "setuptools",
    "pptx": "python-pptx", "psycopg2": "psycopg2-binary", "rest_framework": "djangorestframework",
    "serial": "pyserial", "skimage": "scikit-image", "sklearn": "scikit-learn",
    "slugify": "python-slugify", "socks": "PySocks", "telegram": "python-telegram-bot",
    "usb": "pyusb", "websocket": "websocket-client", "win32api": "pywin32",
    "win32con": "pywin32", "win32gui": "pywin32", "wx": "wxPython", "yaml": "PyYAML",
    "zmq": "pyzmq",
}

# Modules that used to come with Python: (version that removed it, what to use now).
REMOVED = {
    "asynchat": ("3.12", "asyncio"), "asyncore": ("3.12", "asyncio"),
    "cgi": ("3.13", "a web framework such as Flask"), "crypt": ("3.13", "hashlib"),
    "distutils": ("3.12", "setuptools (python3 -m pip install setuptools)"),
    "imghdr": ("3.13", "the filetype package"), "imp": ("3.12", "importlib"),
    "pipes": ("3.13", "shlex or subprocess"), "smtpd": ("3.12", "the aiosmtpd package"),
    "telnetlib": ("3.13", "the telnetlib3 package"),
}

# Commands that also start as "python3 -m <name>".
RUNS_AS_MODULE = {
    "black", "coverage", "flake8", "flask", "isort", "jupyter", "mypy", "pip", "pip3", "pipx",
    "poetry", "pylint", "pytest", "ruff", "tox", "twine", "uvicorn", "virtualenv",
}

# The official page to install some common commands from.
HOMEPAGES = {
    "aws": "https://aws.amazon.com/cli/", "az": "https://learn.microsoft.com/cli/azure/",
    "brew": "https://brew.sh", "bun": "https://bun.sh", "cargo": "https://rustup.rs",
    "code": "https://code.visualstudio.com", "conda": "https://docs.conda.io",
    "deno": "https://deno.com", "docker": "https://docs.docker.com/get-docker/",
    "dotnet": "https://dotnet.microsoft.com/download", "gcloud": "https://cloud.google.com/sdk",
    "gh": "https://cli.github.com", "git": "https://git-scm.com/downloads",
    "go": "https://go.dev/doc/install", "java": "https://adoptium.net",
    "javac": "https://adoptium.net", "kubectl": "https://kubernetes.io/docs/tasks/tools/",
    "node": "https://nodejs.org", "npm": "https://nodejs.org", "npx": "https://nodejs.org",
    "php": "https://www.php.net/downloads", "python": "https://www.python.org/downloads/",
    "python3": "https://www.python.org/downloads/", "ruby": "https://www.ruby-lang.org",
    "rustc": "https://rustup.rs", "terraform": "https://developer.hashicorp.com/terraform/install",
    "uv": "https://docs.astral.sh/uv/",
}
