import boto3
import os
from botocore.exceptions import NoCredentialsError, ClientError

def upload_to_s3(file_bytes, bucket_name, object_name):
    """
    Upload a file in bytes to an S3 bucket

    :param file_bytes: Bytes of the file to upload
    :param bucket_name: Bucket to upload to
    :param object_name: S3 object name
    :return: True if file was uploaded, False and error message otherwise
    """
    s3_client = boto3.client(
        's3',
        aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
        aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
        region_name=os.getenv('AWS_DEFAULT_REGION', 'us-east-1')
    )
    try:
        s3_client.put_object(Bucket=bucket_name, Key=object_name, Body=file_bytes, ContentType='application/pdf')
        return True, f"Successfully uploaded to {bucket_name}/{object_name}"
    except NoCredentialsError:
        return False, "AWS credentials not available."
    except ClientError as e:
        return False, f"AWS Error: {e}"
    except Exception as e:
        return False, f"Unexpected error: {e}"
