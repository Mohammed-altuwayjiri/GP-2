import json
import boto3
import uuid
import logging
from analysis import analyze_review

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Connect to DynamoDB
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('FeedBack-Analyser')

# Connect to Amazon SNS
sns = boto3.client('sns')

TOPIC_ARN = "arn:aws:sns:eu-north-1:166889922951:GP2-Feedback-Alerts"


def lambda_handler(event, context):
    try:
        body = json.loads(event["body"])
        review = body.get("review")

        if not review:
            return {
                "statusCode": 400,
                "body": json.dumps({
                    "error": "Review is required"
                })
            }

        # Run AI model
        result = analyze_review(review)

        category = result["category"]
        opinion = result["opinion"]
        review_id = str(uuid.uuid4())

        # Save feedback to DynamoDB
        table.put_item(Item={
            "review_id": review_id,
            "review": review,
            "category": category,
            "opinion": opinion
        })

        # Send email notification using SNS
        try:
            message = (
                "Dear Admin,\n\n"
                "A new customer review has been received.\n\n"
                f"Review ID: {review_id}\n"
                f"Review: {review}\n"
                f"Category: {category}\n"
                f"Sentiment: {opinion}\n\n"
                "Status: Saved successfully in DynamoDB.\n\n"
                "Regards,\n"
                "Opinion.AI System"
            )

            response = sns.publish(
                TopicArn=TOPIC_ARN,
                Subject="Opinion.AI - New Feedback Alert",
                Message=message
            )

            logger.info(
                "SNS notification published: %s",
                response["MessageId"]
            )

        except Exception:
            logger.exception("SNS notification failed")

        return {
            "statusCode": 200,
            "body": json.dumps({
                "review": review,
                "category": category,
                "opinion": opinion
            })
        }

    except Exception:
        logger.exception("Feedback processing failed")

        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": "Unable to process feedback"
            })
        }
