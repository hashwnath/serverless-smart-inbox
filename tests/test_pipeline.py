"""
🧪 Test Pipeline - Upload Sample Messages and Verify Routing
=============================================================

This script:
1. Uploads sample messages to the S3 inbox
2. Waits for Lambda processing
3. Checks the SQS queues for routed messages
4. Displays results
"""

import boto3
import os
import time
import json
from datetime import datetime

# Configuration
AWS_PROFILE = "smart-inbox"
AWS_REGION = "us-east-1"
BUCKET_NAME = "antigravity-smart-inbox-575108947599"

SAMPLE_MESSAGES_DIR = "sample_messages"


def upload_sample_messages():
    """
    Uploads all sample messages to the S3 inbox folder.
    """
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    s3_client = session.client('s3')
    
    print("\n📤 Uploading sample messages to S3...")
    print("="*50)
    
    uploaded = []
    
    for filename in os.listdir(SAMPLE_MESSAGES_DIR):
        if filename.endswith('.txt'):
            filepath = os.path.join(SAMPLE_MESSAGES_DIR, filename)
            
            # Create unique key with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            s3_key = f"inbox/{timestamp}_{filename}"
            
            try:
                with open(filepath, 'r') as f:
                    content = f.read()
                
                s3_client.put_object(
                    Bucket=BUCKET_NAME,
                    Key=s3_key,
                    Body=content,
                    ContentType='text/plain'
                )
                
                print(f"✅ Uploaded: {filename}")
                print(f"   → s3://{BUCKET_NAME}/{s3_key}")
                uploaded.append(s3_key)
                
                # Small delay between uploads to ensure separate Lambda invocations
                time.sleep(1)
                
            except Exception as e:
                print(f"❌ Error uploading {filename}: {e}")
    
    return uploaded


def wait_for_processing(wait_seconds=15):
    """
    Waits for Lambda to process the uploaded messages.
    """
    print(f"\n⏳ Waiting {wait_seconds} seconds for Lambda processing...")
    
    for i in range(wait_seconds):
        print(f"   {wait_seconds - i} seconds remaining...", end='\r')
        time.sleep(1)
    
    print("\n✅ Processing time complete!")


def check_queues():
    """
    Checks all SQS queues for routed messages.
    """
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    sqs_client = session.client('sqs')
    
    queues = {
        'POSITIVE': 'smart-inbox-positive-messages',
        'NEUTRAL': 'smart-inbox-neutral-messages',
        'NEGATIVE': 'smart-inbox-negative-messages'
    }
    
    results = {}
    
    print("\n📬 Checking SQS queues for routed messages...")
    print("="*50)
    
    for sentiment, queue_name in queues.items():
        try:
            # Get queue URL
            response = sqs_client.get_queue_url(QueueName=queue_name)
            queue_url = response['QueueUrl']
            
            # Get queue attributes
            attrs = sqs_client.get_queue_attributes(
                QueueUrl=queue_url,
                AttributeNames=['ApproximateNumberOfMessages']
            )
            msg_count = int(attrs['Attributes']['ApproximateNumberOfMessages'])
            
            # Receive messages (without deleting)
            messages = []
            if msg_count > 0:
                recv_response = sqs_client.receive_message(
                    QueueUrl=queue_url,
                    MaxNumberOfMessages=10,
                    VisibilityTimeout=5,
                    WaitTimeSeconds=2,
                    MessageAttributeNames=['All']
                )
                messages = recv_response.get('Messages', [])
            
            # Display results
            emoji = {
                'POSITIVE': '😊',
                'NEUTRAL': '😐',
                'NEGATIVE': '😠'
            }[sentiment]
            
            print(f"\n{emoji} {sentiment} Queue: {queue_name}")
            print(f"   Messages in queue: {msg_count}")
            
            for msg in messages:
                body = json.loads(msg['Body'])
                print(f"\n   📧 Message from: {body['metadata']['source']}")
                print(f"      Sentiment: {body['sentiment']['detected']}")
                print(f"      Scores: P={body['sentiment']['scores']['positive']:.2f}, "
                      f"N={body['sentiment']['scores']['negative']:.2f}, "
                      f"Neu={body['sentiment']['scores']['neutral']:.2f}")
                print(f"      Content preview: {body['content'][:100]}...")
            
            results[sentiment] = {
                'queue_name': queue_name,
                'message_count': msg_count,
                'messages': messages
            }
            
        except Exception as e:
            print(f"❌ Error checking {queue_name}: {e}")
            results[sentiment] = {'error': str(e)}
    
    return results


def check_processed_folder():
    """
    Checks the processed folder for archived messages.
    """
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    s3_client = session.client('s3')
    
    print("\n📁 Checking processed folder for archived messages...")
    print("="*50)
    
    try:
        response = s3_client.list_objects_v2(
            Bucket=BUCKET_NAME,
            Prefix='processed/'
        )
        
        objects = response.get('Contents', [])
        
        if len(objects) <= 1:  # Only folder marker
            print("   No processed messages yet")
        else:
            print(f"   Found {len(objects) - 1} archived message(s):")
            for obj in objects:
                if not obj['Key'].endswith('/'):
                    print(f"   📄 {obj['Key']}")
        
    except Exception as e:
        print(f"❌ Error checking processed folder: {e}")


def main():
    """
    Main test function.
    """
    print("\n" + "="*60)
    print("🧪 SMART INBOX - END-TO-END PIPELINE TEST")
    print("="*60)
    
    # Step 1: Upload sample messages
    uploaded = upload_sample_messages()
    
    if not uploaded:
        print("\n❌ No messages uploaded. Check the sample_messages folder.")
        return
    
    # Step 2: Wait for processing
    wait_for_processing(15)
    
    # Step 3: Check queues
    results = check_queues()
    
    # Step 4: Check processed folder
    check_processed_folder()
    
    # Summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    
    total_processed = sum(
        r.get('message_count', 0) 
        for r in results.values() 
        if isinstance(r, dict)
    )
    
    print(f"""
    Messages uploaded: {len(uploaded)}
    Messages routed: {total_processed}
    
    Queue Distribution:
    😊 Positive: {results.get('POSITIVE', {}).get('message_count', 0)}
    😐 Neutral: {results.get('NEUTRAL', {}).get('message_count', 0)}
    😠 Negative: {results.get('NEGATIVE', {}).get('message_count', 0)}
    """)
    
    if total_processed == len(uploaded):
        print("✅ All messages processed successfully!")
    elif total_processed > 0:
        print("⚠️ Some messages may still be processing. Wait and re-run.")
    else:
        print("❌ No messages found in queues. Check Lambda logs.")


if __name__ == "__main__":
    main()
