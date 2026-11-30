# AndmtaBot

> **ልዩ ልዩን የእግዚአብሔርን ጸጋ ደጋግ መጋቢዎች እንደ መሆናችሁ፥ እያንዳንዳችሁ የጸጋን ስጦታ እንደ ተቀበላችሁ መጠን በዚያው ጸጋ እርስ በርሳችሁ አገልግሉ**  
> *፩ኛ የጴጥሮስ መልእክት ፬:፲*

## About

**AndmtaBot** is a collaborative Bible study platform built on Telegram. It allows users to create and participate in Bible-study quizzes while providing a shared workspace for creating, organizing, collaborating on, and analyzing study materials. The project is intended to serve the **Gibi Gubae** community by providing a common platform where members can contribute their knowledge, skills, and work for the benefit of others.

For the complete product description and planned functionality, see:

[`doc/description.md`](doc/description.md)

---

## Features

### Workbooks

Create and organize Bible-study materials into **workbooks**.

A workbook can contain multiple quizzes and can be shared with other users.

### Multiple Quizzes

Each workbook can contain multiple quizzes, allowing an entire Bible-study topic, book, or curriculum to be organized in one place.

### Collaboration

Workbooks can be shared between users. The creator can give other members different permissions, allowing them to view, contribute, edit, or manage the workbook.

### Permission Management

Workbook owners can control what collaborators are allowed to do.

This allows multiple people to work together without giving everyone full access.

### Multiple Administrators

The platform supports multiple administrators so that the responsibility of managing the service does not depend on a single person.

### Statistics & Analytics

The system collects quiz activity and provides useful statistics such as:

- Leaderboards
- Average quiz completion time
- Accuracy
- Scores
- Participation
- Consistency
- Progress
- Workbook-level statistics

### Custom Rankings

Ranking does not have to be based only on score.

Ranking criteria can be customized to prioritize:

- Accuracy
- Speed
- Consistency
- Participation
- Or a combination of multiple criteria

### On-Demand Dashboards

Dashboards can be generated when needed based on different criteria.

For example:

- Per workbook
- Per quiz
- Per user
- Per study group
- Per time period
- Overall statistics

### Data Export

Study and quiz data can be exported for further analysis.

Supported formats include:

- CSV
- Parquet

This allows the data to be used with tools such as Python, Pandas, Apache Spark, Power BI, and other data-analysis tools.

### Telegram-Native

The platform is designed to work directly through Telegram, providing a familiar interface for users while taking advantage of Telegram's bot capabilities.

---

## Contributors

AndmtaBot is a community project. Contributors include:

- Members of the [`4kiloGG`](https://github.com/4kiloGG) GitHub organization
- Other recognized members of the **Gibi Gubae** community
- Community members who are invited to contribute to the project

We encourage contributors to use their skills to improve the platform and make it more useful for the community.

---

## Contributing

Contributions are welcome from members of the project community.

Before contributing, please read:

- [`doc/description.md`](doc/description.md) — Product description and requirements
- Project documentation
- Existing issues and discussions

Typical contributions may include:

- New features
- Bug fixes
- Quiz functionality
- Workbook functionality
- Permission management
- Analytics
- Dashboard development
- Data engineering
- Telegram bot functionality
- Testing
- Documentation
- UI/UX improvements

Please create an issue or discuss significant changes with the project maintainers before starting large features.

---

## Project Documentation

| Document | Description |
|---|---|
| [`doc/description.md`](doc/description.md) | Full product description |
| [`doc/Execution_Plan.md`](doc/Execution_Plan.md) | Detailed architecture and implementation roadmap |
| `README.md` | Project overview and contribution guide |

---

## Development Quickstart

The first backend scaffold is in place under [`app/`](app). It currently provides:

- A FastAPI application factory in [`app/main.py`](app/main.py)
- Environment-based settings in [`app/config.py`](app/config.py)
- A root health endpoint at `/health`
- A versioned API status endpoint at `/api/v1/status`

Create a virtual environment and install the development dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Run the API locally:

```bash
uvicorn app.main:app --reload
```

Run the Telegram bot after setting `ANDMTABOT_TELEGRAM_BOT_TOKEN` and starting the API:

```bash
andmtabot-bot
```

The same bot can be started without installing the console command:

```bash
python -m app.bot
```

Set `ANDMTABOT_BOT_API_KEY` in `.env` to the same random secret for the API and bot
(see `.env.example` for the generation command). Use HTTPS between separate hosts.

Apply the PostgreSQL schema to Supabase by setting `ANDMTABOT_DATABASE_URL` to the
Supabase connection string from the dashboard's **Connect** page, then run:

```bash
python scripts/apply_supabase_migration.py
```

Run migrations for existing deployments too, using the database owner connection.
Set `ANDMTABOT_AUTO_CREATE_DB=false` in production; migrations apply the database access rules.

Run the current standard-library checks:

```bash
python3 -m compileall app tests
python3 -m unittest discover -s tests
```

---

## License

See the [`LICENSE`](LICENSE) file for licensing information.
