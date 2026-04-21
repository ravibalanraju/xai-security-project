import argparse

from model.train_model import train_model


def main():
    parser = argparse.ArgumentParser(description="Explainable AI-based security alert system")
    parser.add_argument("command", choices=["train", "serve"], help="Action to run")
    args = parser.parse_args()

    if args.command == "train":
        train_model()
        return

    from app.app import app

    app.run(debug=True)


if __name__ == "__main__":
    main()
