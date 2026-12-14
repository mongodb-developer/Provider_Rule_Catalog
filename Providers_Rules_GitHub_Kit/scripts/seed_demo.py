"""Seed the sample rule catalog and request its Vector Search index."""

from getpass import getpass

from pymongo.errors import PyMongoError

from atlas import COLLECTION, DATABASE, INDEX, IndexDefinitionError, collection, connect, seed


def main() -> None:
    uri = getpass("Atlas connection URI: ").strip()
    if not uri:
        raise SystemExit("An Atlas connection URI is required.")

    try:
        with connect(uri) as client:
            inserted, status = seed(collection(client))
    except IndexDefinitionError as error:
        raise SystemExit(str(error)) from None
    except (PyMongoError, ValueError) as error:
        raise SystemExit(
            f"Atlas setup failed ({type(error).__name__}). Check the URI and database permissions."
        ) from None

    print(f"{DATABASE}.{COLLECTION}: {inserted} new rules")
    print(f"{INDEX}: {status.get('status', 'UNKNOWN')}")
    if not status.get("queryable"):
        print("Check index status again before running Vector Search.")


if __name__ == "__main__":
    main()
