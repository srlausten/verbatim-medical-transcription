import json

import boto3

from verbatim_transcription import constants
from verbatim_transcription.main import run_verbatim as lambda_verbatim

s3_client = boto3.client("s3")


def lambda_handler(event, context):
    # Extract bucket and key from the S3 event
    bucket_name = event["detail"]["bucket"]["name"]
    key = event["detail"]["object"]["key"]

    # Download the file to a temporary location
    temp_path = f"/tmp/{key}"
    s3_client.download_file(bucket_name, key, temp_path)

    # Process the file
    result = lambda_verbatim(temp_path)

    # Upload the processed notes back to S3
    output_key = f'transcriptions/{result["uid"]}.json'
    s3_client.put_object(
        Bucket=constants.BUCKET_NAME,
        Key=output_key,
        Body=json.dumps(result["notes"], indent=2),
    )

    return {
        "statusCode": 200,
        "body": json.dumps(
            {"message": "Processing completed successfully", "uid": result["uid"]}
        ),
    }
