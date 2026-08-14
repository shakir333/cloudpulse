# CloudPulse

CloudPulse is a lightweight observability platform built to monitor the health, availability, and response time of my deployed NBA Stats Analyzer application.

The project started from a simple problem: after deploying NBA Stats Analyzer, I wanted a way to monitor whether the application was healthy, track its response time over time, detect repeated failures, and reduce cold-start delays.

## Live Application

**CloudPulse Dashboard:**
https://cloudpulse-n80z.onrender.com/dashboard

**Monitored Application:**
https://nba-stat-analyzers.onrender.com

**NBA Health Endpoint:**
https://nba-stat-analyzers.onrender.com/health

## Features

* Scheduled HTTP health checks
* Manual health checks through the API
* Response-time measurement
* Historical check storage with SQLite
* Uptime percentage calculation
* Consecutive-failure detection
* Configurable failure threshold
* Error categorization:

  * Timeout
  * Connection error
  * Bad HTTP status
  * General request error
* FastAPI REST endpoints
* Jinja2 monitoring dashboard
* Basic SSRF protection for monitor URLs
* Automatic database initialization
* Automatic seeding of the NBA Stats Analyzer monitor
* GitHub Actions keep-warm workflow

## Architecture

```text
GitHub Actions
      |
      | periodic health request
      v
NBA Stats Analyzer
      |
      | /health
      v
CloudPulse
      |
      +-- HTTP checker
      +-- latency measurement
      +-- error categorization
      +-- failure-threshold logic
      +-- APScheduler
      +-- SQLite history
      |
      v
Jinja2 Dashboard
```

CloudPulse uses APScheduler for in-process scheduled monitoring while the service is running.

A separate GitHub Actions workflow periodically requests the NBA Stats Analyzer health endpoint so the deployed application continues receiving traffic even when CloudPulse itself is inactive.

## Tech Stack

* Python
* FastAPI
* SQLite
* APScheduler
* Requests
* Pydantic
* Jinja2
* GitHub Actions
* Render

## API Endpoints

### `GET /`

Confirms that CloudPulse is running.

### `POST /monitors`

Creates a monitor after validating the submitted URL.

### `GET /monitors`

Returns all configured monitors.

### `POST /monitors/{monitor_id}/check-now`

Immediately performs a health check and stores the result.

### `GET /monitors/{monitor_id}/checks`

Returns historical checks for a monitor.

### `GET /monitors/{monitor_id}/status`

Returns the current calculated status, failure count, and latest check.

### `GET /heartbeat`

Confirms CloudPulse is awake and immediately performs a check against the NBA Stats Analyzer.

### `GET /dashboard`

Displays the monitoring dashboard.

## Failure Detection

CloudPulse does not consider an application down after a single failed request.

Each monitor has a configurable `failure_threshold`. The NBA Stats Analyzer currently uses a threshold of three consecutive failures.

```text
1 failure  -> Operational
2 failures -> Operational
3 failures -> Down
Successful check -> failure count resets
```

This reduces false outage reports caused by temporary network failures or short service interruptions.

## Health Checking

NBA Stats Analyzer exposes a dedicated `/health` endpoint.

The endpoint verifies:

* The Flask application is responding
* The SQLite database is reachable

A healthy response returns HTTP `200`.

CloudPulse records:

* HTTP status code
* Response time
* Success or failure
* Error category
* Timestamp

## Security

Monitor URLs are validated before being stored.

CloudPulse performs basic SSRF protection by resolving monitor hostnames and rejecting addresses that resolve to localhost, private networks, or other non-public IP addresses.

This is intentionally a lightweight MVP-level defense rather than a complete production SSRF protection system.

## Keep-Warm Automation

A GitHub Actions workflow sends a request to the NBA Stats Analyzer health endpoint every 10 minutes.

This provides regular inbound traffic to the deployed application and reduces cold-start delays for users.

The workflow can also be triggered manually from the GitHub Actions interface.

## Local Setup

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it and install dependencies:

```bash
pip install -r requirements.txt
```

Start CloudPulse:

```bash
uvicorn app:app --reload
```

Then visit:

```text
http://127.0.0.1:8000/dashboard
```

FastAPI documentation is available at:

```text
http://127.0.0.1:8000/docs
```

## Current Limitations

CloudPulse is intentionally an MVP.

The current version uses SQLite and an in-process scheduler to keep the architecture simple and easy to deploy.

Monitoring history stored on the free Render instance should not be treated as permanent storage.

The current scheduler loads configured monitors when CloudPulse starts, so newly created monitors may require an application restart before receiving automatic scheduled checks.

GitHub Actions provides the production keep-warm trigger, while APScheduler handles monitoring while the CloudPulse process is active.

## Future Roadmap

* AWS Lambda + EventBridge scheduling
* DynamoDB persistence
* Incident open/recovery alerts
* Email or Discord notifications
* p95 latency metrics
* Automated pytest coverage
* GitHub Actions test pipeline
* Full incident state machine
* React + TypeScript dashboard
* Authentication
* Public status pages
* Docker
* Terraform
* CloudWatch and structured logging
* Multi-region monitoring

## Why I Built It

After deploying NBA Stats Analyzer, I wanted to build the infrastructure around the application rather than stop at the application itself.

CloudPulse gave me experience working with health endpoints, scheduled jobs, HTTP monitoring, persistent telemetry, failure detection, deployment, security validation, and production automation.
