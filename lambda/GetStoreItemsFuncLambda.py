import json
import logging
import os
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key


logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
TABLE_NAME = os.environ["TABLE_NAME"]
table = dynamodb.Table(TABLE_NAME)


def json_default(value):
    """
    Convert DynamoDB numbers to JSON numbers.
    """
    if isinstance(value, Decimal):
        if value % 1 == 0:
            return int(value)
        return float(value)

    raise TypeError(f"Cannot serialize {type(value).__name__}")


def lambda_handler(event, context):
    # Default to Provo if no store was supplied.
    parameters = event.get("queryStringParameters") or {}
    store = (parameters.get("store") or "provo").lower()

    headers = {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": "*",
    }

    try:
        response = table.query(
            KeyConditionExpression=Key("store_id").eq(store)
        )
        logger.info("Store items query completed")

        return {
            "statusCode": 200,
            "headers": headers,
            "body": json.dumps(
                {
                    "store": store,
                    "items": response.get("Items", []),
                },
                default=json_default,
            ),
        }

    except Exception:
        logger.exception("Error querying DynamoDB")

        return {
            "statusCode": 500,
            "headers": headers,
            "body": json.dumps({"message": "Internal Server Error"}),
        }
