import boto3
import os
import streamlit as st
from botocore.exceptions import NoCredentialsError, ClientError


def _get_aws_credentials():
    """Get AWS credentials from env vars or Streamlit secrets."""
    key_id = os.getenv('AWS_ACCESS_KEY_ID')
    secret = os.getenv('AWS_SECRET_ACCESS_KEY')
    region = os.getenv('AWS_DEFAULT_REGION')

    # Fall back to Streamlit secrets if env vars not set
    if not key_id or not secret:
        try:
            key_id = key_id or st.secrets.get('AWS_ACCESS_KEY_ID', '')
            secret = secret or st.secrets.get('AWS_SECRET_ACCESS_KEY', '')
            region = region or st.secrets.get('AWS_DEFAULT_REGION', 'us-east-1')
        except Exception:
            pass

    return key_id, secret, region or 'us-east-1'


def upload_to_s3(file_bytes, bucket_name, object_name):
    """
    Upload a file in bytes to an S3 bucket.

    :param file_bytes: Bytes of the file to upload
    :param bucket_name: Bucket to upload to
    :param object_name: S3 object name
    :return: (True, success_msg) or (False, error_msg)
    """
    key_id, secret, region = _get_aws_credentials()

    if not key_id or not secret:
        return False, "AWS credentials not configured. Add AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY to your .env or Streamlit secrets."

    s3_client = boto3.client(
        's3',
        aws_access_key_id=key_id,
        aws_secret_access_key=secret,
        region_name=region
    )
    try:
        s3_client.put_object(
            Bucket=bucket_name,
            Key=object_name,
            Body=file_bytes,
            ContentType='application/pdf'
        )
        return True, f"✅ Successfully uploaded to s3://{bucket_name}/{object_name}"
    except NoCredentialsError:
        return False, "AWS credentials are invalid or expired."
    except ClientError as e:
        return False, f"AWS Error: {e}"
    except Exception as e:
        return False, f"Unexpected error: {e}"
