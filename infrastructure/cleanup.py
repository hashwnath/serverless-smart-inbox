"""
🧹 Cleanup Script - Remove All Smart Inbox AWS Resources
=========================================================

IMPORTANT: This script will DELETE all resources created for the Smart Inbox.
Run this when you're done with the project to avoid ongoing charges.

Order of deletion:
1. Remove S3 bucket notification
2. Delete Lambda function
3. Delete IAM role and policies
4. Delete SQS queues
5. Empty and delete S3 bucket
"""

import boto3
import json
import time
from botocore.exceptions import ClientError

# Configuration
AWS_PROFILE = "smart-inbox"
AWS_REGION = "us-east-1"
AWS_ACCOUNT_ID = "575108947599"

BUCKET_NAME = "antigravity-smart-inbox-575108947599"
FUNCTION_NAME = "smart-inbox-sentiment-analyzer"
ROLE_NAME = "smart-inbox-lambda-role"

QUEUES = [
    "smart-inbox-positive-messages",
    "smart-inbox-neutral-messages",
    "smart-inbox-negative-messages"
]


def delete_lambda_function():
    """Deletes the Lambda function."""
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    lambda_client = session.client('lambda')
    
    print("\n⚡ Deleting Lambda function...")
    
    try:
        lambda_client.delete_function(FunctionName=FUNCTION_NAME)
        print(f"   ✅ Deleted: {FUNCTION_NAME}")
        return True
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            print(f"   ℹ️ Function not found: {FUNCTION_NAME}")
        else:
            print(f"   ❌ Error: {e}")
        return False


def delete_iam_role():
    """Deletes the IAM role and attached policies."""
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    iam_client = session.client('iam')
    
    print("\n🔐 Deleting IAM role...")
    
    try:
        # First, delete inline policies
        policies = iam_client.list_role_policies(RoleName=ROLE_NAME)
        for policy_name in policies.get('PolicyNames', []):
            iam_client.delete_role_policy(RoleName=ROLE_NAME, PolicyName=policy_name)
            print(f"   ✅ Deleted inline policy: {policy_name}")
        
        # Then delete the role
        iam_client.delete_role(RoleName=ROLE_NAME)
        print(f"   ✅ Deleted role: {ROLE_NAME}")
        return True
        
    except ClientError as e:
        if e.response['Error']['Code'] == 'NoSuchEntity':
            print(f"   ℹ️ Role not found: {ROLE_NAME}")
        else:
            print(f"   ❌ Error: {e}")
        return False


def delete_sqs_queues():
    """Deletes all SQS queues."""
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    sqs_client = session.client('sqs')
    
    print("\n📬 Deleting SQS queues...")
    
    for queue_name in QUEUES:
        try:
            response = sqs_client.get_queue_url(QueueName=queue_name)
            queue_url = response['QueueUrl']
            sqs_client.delete_queue(QueueUrl=queue_url)
            print(f"   ✅ Deleted: {queue_name}")
        except ClientError as e:
            if e.response['Error']['Code'] == 'AWS.SimpleQueueService.NonExistentQueue':
                print(f"   ℹ️ Queue not found: {queue_name}")
            else:
                print(f"   ❌ Error deleting {queue_name}: {e}")


def empty_and_delete_s3_bucket():
    """Empties and deletes the S3 bucket."""
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    s3_client = session.client('s3')
    s3_resource = session.resource('s3')
    
    print("\n📦 Deleting S3 bucket...")
    
    try:
        # First, remove bucket notification configuration
        s3_client.put_bucket_notification_configuration(
            Bucket=BUCKET_NAME,
            NotificationConfiguration={}
        )
        print("   ✅ Removed bucket notifications")
        
        # Delete all objects (including versions)
        bucket = s3_resource.Bucket(BUCKET_NAME)
        
        # Delete all object versions
        bucket.object_versions.delete()
        print("   ✅ Deleted all objects")
        
        # Delete the bucket
        s3_client.delete_bucket(Bucket=BUCKET_NAME)
        print(f"   ✅ Deleted bucket: {BUCKET_NAME}")
        return True
        
    except ClientError as e:
        if e.response['Error']['Code'] == 'NoSuchBucket':
            print(f"   ℹ️ Bucket not found: {BUCKET_NAME}")
        else:
            print(f"   ❌ Error: {e}")
        return False


def main():
    """Main cleanup function."""
    print("\n" + "="*60)
    print("🧹 SMART INBOX - CLEANUP (RESOURCE DELETION)")
    print("="*60)
    print("""
    ⚠️  WARNING: This will DELETE all Smart Inbox resources!
    
    Resources to be deleted:
    - Lambda function: smart-inbox-sentiment-analyzer
    - IAM role: smart-inbox-lambda-role
    - SQS queues: positive, neutral, negative
    - S3 bucket: antigravity-smart-inbox-575108947599
    
    This action CANNOT be undone!
    """)
    
    confirm = input("Type 'DELETE' to confirm: ")
    
    if confirm != 'DELETE':
        print("\n❌ Cleanup cancelled.")
        return
    
    print("\n🚀 Starting cleanup...")
    
    # Delete in reverse order of dependencies
    delete_lambda_function()
    time.sleep(2)  # Wait for Lambda to fully delete
    
    delete_iam_role()
    delete_sqs_queues()
    empty_and_delete_s3_bucket()
    
    print("\n" + "="*60)
    print("✅ CLEANUP COMPLETE!")
    print("="*60)
    print("""
    All Smart Inbox resources have been deleted.
    
    Next steps:
    1. Verify in AWS Console that resources are gone
    2. Consider rotating or deleting the IAM user credentials
    3. Remove the AWS profile: 
       aws configure --profile smart-inbox (and leave fields empty)
    
    Thank you for using Smart Inbox! 👋
    """)


if __name__ == "__main__":
    main()
