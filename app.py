"""Application entry point: run with `python app.py`."""

from support_app import create_app


app = create_app()


if __name__ == "__main__":
    app.run(debug=False)
