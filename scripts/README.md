# Deployment scripts

These scripts were written while deploying the app to a CentOS 7 cloud server. Only the first group is needed for a normal install. The rest were used to find and fix problems on that server and are kept as a record.

The Node scripts connect over SSH with the `ssh2` package. They read the server address and login from the environment variables `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_PASS` and `DEPLOY_PORT`. No password is stored in this repository.

## The install that the live site uses

| Script | Runs on | What it does |
|---|---|---|
| `bootstrap.sh` | the server | Installs Nginx, sets up Python 3.11 and the Python packages, prepares the front end, writes the `.env` file, loads the demo data, creates the `jobtrack` systemd service and the Nginx site, and starts both. |
| `deploy_remote.js` | your computer | Packs the project, uploads it to `/opt/jobtrack`, and runs `bootstrap.sh` there. |
| `finish_deploy.js` | your computer | Uploads the built front end and runs `bootstrap.sh` again. |
| `continue_remote.js` | your computer | Uploads a new copy of `bootstrap.sh` and runs it again. |

**Warning:** `deploy_remote.js` deletes `/opt/jobtrack` before unpacking the new copy. The SQLite database file is inside that folder, so this script is for a first install only. To update a running site, upload the changed files and restart the service with `systemctl restart jobtrack`.

## Fixes for the old OpenSSL on CentOS 7

CentOS 7 ships OpenSSL 1.0.2. Python 3.11 needs OpenSSL 1.1.1 or later, so `pip` could not open HTTPS connections at first.

| Script | Runs on | What it does |
|---|---|---|
| `fix_python_ssl.sh` | the server | Rebuilds Python 3.11 against the `openssl11` packages. |
| `build_ssl_mod.sh` | the server | Tests linking against OpenSSL 1.1.1 and builds Python's `_ssl` module. |
| `offline_pip.sh` | the server | Downloads the Python packages with the system Python and installs them into Python 3.11 without a network connection. |
| `repair_ssl.js` | your computer | Puts the OpenSSL library links on the server back in order. |
| `run_fix.js`, `run_ssl.js`, `run_offline.js` | your computer | Upload one of the three shell scripts above, run it, then run `bootstrap.sh`. |

## Read-only checks

| Script | What it prints |
|---|---|
| `probe_server.js` | which tools are installed on the server |
| `probe_urls.js` | which download mirrors the server can reach |
| `diag.js` | the OpenSSL headers and libraries on the server |
| `check_site.js` | the firewall rules, the Nginx sites and whether the site answers |

## The Docker path (not used on the live site)

`deploy_remote.py` uploads the project, installs Docker and runs `docker compose up -d --build` with the `docker-compose.yml` in the repository root.
