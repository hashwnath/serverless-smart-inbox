"""
📦 Step 1: Create S3 Bucket for Incoming Messages
=================================================

EDUCATIONAL NOTES:
------------------
Amazon S3 (Simple Storage Service) is object storage that stores data as objects
within buckets. In our Smart Inbox, S3 acts as the "inbox" where messages land.

Key Concepts:
- Bucket: A container for objects (like a folder)
- Object: The file/data you store (our email/message files)
- Event Notifications: S3 can trigger Lambda when files are uploaded

This script creates the S3 bucket that will:
1. Receive incoming message files
2. Trigger our Lambda function when new files arrive
"""

import boto3
import json
from botocore.exceptions import ClientError

# Configuration
AWS_PROFILE = "smart-inbox"
AWS_REGION = "us-east-1"
BUCKET_NAME = "antigravity-smart-inbox-575108947599"

def create_s3_bucket():
    """
    Creates an S3 bucket for storing incoming messages.
    
    Returns:
        bool: True if bucket created successfully, False otherwise
    """
    # Create boto3 session with our profile
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    s3_client = session.client('s3')
    
    try:
        # Note: us-east-1 doesn't need LocationConstraint
        if AWS_REGION == 'us-east-1':
            s3_client.create_bucket(Bucket=BUCKET_NAME)
        else:
            s3_client.create_bucket(
                Bucket=BUCKET_NAME,
                CreateBucketConfiguration={'LocationConstraint': AWS_REGION}
            )
        
        print(f"✅ Successfully created bucket: {BUCKET_NAME}")
        
        # Enable versioning (best practice for data protection)
        s3_client.put_bucket_versioning(
            Bucket=BUCKET_NAME,
            VersioningConfiguration={'Status': 'Enabled'}
        )
        print("✅ Enabled versioning on bucket")
        
        # Add bucket tags for organization
        s3_client.put_bucket_tagging(
            Bucket=BUCKET_NAME,
            Tagging={
                'TagSet': [
                    {'Key': 'Project', 'Value': 'SmartInbox'},
                    {'Key': 'Environment', 'Value': 'Development'},
                ]
            }
        )
        print("✅ Added bucket tags")
        
        return True
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'BucketAlreadyOwnedByYou':
            print(f"ℹ️  Bucket {BUCKET_NAME} already exists and you own it")
            return True
        elif error_code == 'BucketAlreadyExists':
            print(f"❌ Bucket name {BUCKET_NAME} is already taken globally")
            return False
        else:
            print(f"❌ Error creating bucket: {e}")
            return False


def create_inbox_folder():
    """
    Creates a 'folder' (prefix) in S3 for incoming messages.
    
    Note: S3 doesn't have real folders, just prefixes in object keys.
    We create a zero-byte object to make the 'folder' visible in console.
    """
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    s3_client = session.client('s3')
    
    try:
        # Create inbox/ prefix
        s3_client.put_object(
            Bucket=BUCKET_NAME,
            Key='inbox/',
            Body=b''
        )
        print("✅ Created 'inbox/' folder for incoming messages")
        
        # Create processed/ prefix for archived messages
        s3_client.put_object(
            Bucket=BUCKET_NAME,
            Key='processed/',
            Body=b''
        )
        print("✅ Created 'processed/' folder for archived messages")
        
        return True
        
    except ClientError as e:
        print(f"❌ Error creating folders: {e}")
        return False


def main():
    """Main function to set up S3 infrastructure."""
    print("\n" + "="*60)
    print("🚀 STEP 1: Setting up S3 Bucket for Smart Inbox")
    print("="*60 + "\n")
    
    # Step 1: Create the bucket
    print("📦 Creating S3 bucket...")
    if not create_s3_bucket():
        print("\n❌ Failed to create bucket. Exiting.")
        return False
    
    # Step 2: Create folder structure
    print("\n📁 Creating folder structure...")
    if not create_inbox_folder():
        print("\n❌ Failed to create folders. Exiting.")
        return False
    
    print("\n" + "="*60)
    print("✅ S3 SETUP COMPLETE!")
    print("="*60)
    print(f"""
    Summary:
    --------
    🪣 Bucket Name: {BUCKET_NAME}
    📍 Region: {AWS_REGION}
    📂 Folders: inbox/, processed/
    
    Next Step: Run setup_sqs.py to create message queues
    """)
    
    return True


if __name__ == "__main__":
    main()
