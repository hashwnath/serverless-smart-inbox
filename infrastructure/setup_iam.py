"""
🔐 Step 3: Create IAM Role for Lambda Execution
================================================

EDUCATIONAL NOTES:
------------------
AWS IAM (Identity and Access Management) controls who can do what in AWS.
It's the security foundation of all AWS services.

Key Concepts:
- Role: An identity with permissions that can be assumed by AWS services
- Policy: A document defining what actions are allowed/denied
- Trust Policy: Defines WHO can assume the role
- Permissions Policy: Defines WHAT the role can do

Why Lambda needs an IAM Role:
- Lambda functions run as an AWS service, not as your user
- The role gives Lambda permission to access other services
- Follows "least privilege" - only granting necessary permissions

Our Lambda needs access to:
- S3: Read incoming messages from the bucket
- SQS: Send messages to the sentiment queues
- Comprehend: Analyze text for sentiment
- CloudWatch Logs: Write execution logs for debugging
"""

import boto3
import json
import time
from botocore.exceptions import ClientError

# Configuration
AWS_PROFILE = "smart-inbox"
AWS_REGION = "us-east-1"
AWS_ACCOUNT_ID = "575108947599"

ROLE_NAME = "smart-inbox-lambda-role"
BUCKET_NAME = "antigravity-smart-inbox-575108947599"

# Trust policy - allows Lambda service to assume this role
TRUST_POLICY = {
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {
                "Service": "lambda.amazonaws.com"
            },
            "Action": "sts:AssumeRole"
        }
    ]
}

# Permissions policy - what the Lambda can do
PERMISSIONS_POLICY = {
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "CloudWatchLogs",
            "Effect": "Allow",
            "Action": [
                "logs:CreateLogGroup",
                "logs:CreateLogStream",
                "logs:PutLogEvents"
            ],
            "Resource": f"arn:aws:logs:{AWS_REGION}:{AWS_ACCOUNT_ID}:*"
        },
        {
            "Sid": "S3ReadAccess",
            "Effect": "Allow",
            "Action": [
                "s3:GetObject",
                "s3:ListBucket"
            ],
            "Resource": [
                f"arn:aws:s3:::{BUCKET_NAME}",
                f"arn:aws:s3:::{BUCKET_NAME}/*"
            ]
        },
        {
            "Sid": "S3WriteAccess",
            "Effect": "Allow",
            "Action": [
                "s3:PutObject",
                "s3:DeleteObject"
            ],
            "Resource": f"arn:aws:s3:::{BUCKET_NAME}/processed/*"
        },
        {
            "Sid": "SQSSendMessage",
            "Effect": "Allow",
            "Action": [
                "sqs:SendMessage",
                "sqs:GetQueueUrl"
            ],
            "Resource": f"arn:aws:sqs:{AWS_REGION}:{AWS_ACCOUNT_ID}:smart-inbox-*"
        },
        {
            "Sid": "ComprehendAccess",
            "Effect": "Allow",
            "Action": [
                "comprehend:DetectSentiment",
                "comprehend:DetectDominantLanguage"
            ],
            "Resource": "*"
        }
    ]
}


def create_iam_role():
    """
    Creates the IAM role for Lambda execution.
    
    Returns:
        str: The role ARN if successful, None otherwise
    """
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    iam_client = session.client('iam')
    
    try:
        # Create the role with trust policy
        response = iam_client.create_role(
            RoleName=ROLE_NAME,
            AssumeRolePolicyDocument=json.dumps(TRUST_POLICY),
            Description='Execution role for Smart Inbox Lambda function',
            Tags=[
                {'Key': 'Project', 'Value': 'SmartInbox'},
                {'Key': 'Environment', 'Value': 'Development'}
            ]
        )
        
        role_arn = response['Role']['Arn']
        print(f"✅ Created IAM role: {ROLE_NAME}")
        print(f"   ARN: {role_arn}")
        
        return role_arn
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'EntityAlreadyExists':
            # Role exists, get its ARN
            try:
                response = iam_client.get_role(RoleName=ROLE_NAME)
                role_arn = response['Role']['Arn']
                print(f"ℹ️  Role {ROLE_NAME} already exists")
                print(f"   ARN: {role_arn}")
                return role_arn
            except:
                pass
        print(f"❌ Error creating role: {e}")
        return None


def attach_permissions_policy(role_arn: str):
    """
    Creates and attaches the permissions policy to the role.
    
    Note: We're creating an inline policy rather than a managed policy
    for simplicity. In production, you might use managed policies.
    """
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    iam_client = session.client('iam')
    
    policy_name = "smart-inbox-lambda-policy"
    
    try:
        # Attach inline policy to role
        iam_client.put_role_policy(
            RoleName=ROLE_NAME,
            PolicyName=policy_name,
            PolicyDocument=json.dumps(PERMISSIONS_POLICY)
        )
        
        print(f"✅ Attached permissions policy: {policy_name}")
        print("\n   Permissions granted:")
        print("   📝 CloudWatch Logs - For debugging and monitoring")
        print("   📦 S3 Read - To read incoming messages")
        print("   📦 S3 Write - To archive processed messages")
        print("   📬 SQS Send - To route messages by sentiment")
        print("   🧠 Comprehend - To analyze sentiment")
        
        return True
        
    except ClientError as e:
        print(f"❌ Error attaching policy: {e}")
        return False


def save_role_config(role_arn: str):
    """
    Saves the role ARN to a config file for use by Lambda setup.
    """
    config = {
        'role_name': ROLE_NAME,
        'role_arn': role_arn
    }
    
    config_path = "../role_config.json"
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f"\n📄 Saved role configuration to {config_path}")


def main():
    """Main function to set up IAM infrastructure."""
    print("\n" + "="*60)
    print("🚀 STEP 3: Setting up IAM Role for Lambda")
    print("="*60 + "\n")
    
    # Step 1: Create the role
    print("🔐 Creating IAM role...")
    role_arn = create_iam_role()
    
    if not role_arn:
        print("\n❌ Failed to create role. Exiting.")
        return False
    
    # Step 2: Attach permissions
    print("\n📋 Attaching permissions policy...")
    if not attach_permissions_policy(role_arn):
        print("\n❌ Failed to attach policy. Exiting.")
        return False
    
    # Step 3: Save configuration
    save_role_config(role_arn)
    
    # Wait for role to propagate
    print("\n⏳ Waiting 10 seconds for IAM role to propagate...")
    time.sleep(10)
    
    print("\n" + "="*60)
    print("✅ IAM SETUP COMPLETE!")
    print("="*60)
    print(f"""
    Summary:
    --------
    🔐 Role Name: {ROLE_NAME}
    🔗 Role ARN: {role_arn}
    
    Permissions (Least Privilege):
    • CloudWatch Logs - Write logs for debugging
    • S3 - Read from inbox/, write to processed/
    • SQS - Send messages to sentiment queues
    • Comprehend - Detect sentiment in text
    
    Security Note:
    This role follows the "least privilege" principle - it only
    has the minimum permissions needed to function.
    
    Next Step: Run setup_lambda.py to deploy the Lambda function
    """)
    
    return True


if __name__ == "__main__":
    main()
