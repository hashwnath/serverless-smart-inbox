"""
🧠 Smart Inbox Sentiment Analyzer - Lambda Function
====================================================

EDUCATIONAL NOTES:
------------------
This is the core Lambda function that:
1. Triggers when a new message file is uploaded to S3
2. Reads the message content
3. Uses Amazon Comprehend for sentiment analysis
4. Routes the message to the appropriate SQS queue

AWS Lambda Concepts:
- Handler: The entry point function that AWS invokes
- Event: Contains information about what triggered the function
- Context: Contains runtime information (timeout, memory, etc.)
- Cold Start: First invocation takes longer (container startup)

Amazon Comprehend Concepts:
- DetectSentiment: Returns POSITIVE, NEGATIVE, NEUTRAL, or MIXED
- Confidence Scores: Each sentiment has a confidence (0-1)
- Supports multiple languages (auto-detected)

Event Flow:
S3 Upload → Lambda Trigger → Read File → Comprehend → Route to SQS
"""

import json
import boto3
import urllib.parse
import os
from datetime import datetime

# Initialize AWS clients
# Note: In Lambda, we don't need to specify credentials - 
# it uses the execution role automatically
s3_client = boto3.client('s3')
sqs_client = boto3.client('sqs')
comprehend_client = boto3.client('comprehend')

# Configuration - using environment variables (best practice)
AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')
ACCOUNT_ID = os.environ.get('ACCOUNT_ID', '575108947599')

# SQS Queue URLs (set via environment variables in Lambda)
QUEUE_URLS = {
    'POSITIVE': os.environ.get('SQS_POSITIVE_URL', 
        f'https://sqs.{AWS_REGION}.amazonaws.com/{ACCOUNT_ID}/smart-inbox-positive-messages'),
    'NEGATIVE': os.environ.get('SQS_NEGATIVE_URL',
        f'https://sqs.{AWS_REGION}.amazonaws.com/{ACCOUNT_ID}/smart-inbox-negative-messages'),
    'NEUTRAL': os.environ.get('SQS_NEUTRAL_URL',
        f'https://sqs.{AWS_REGION}.amazonaws.com/{ACCOUNT_ID}/smart-inbox-neutral-messages'),
    'MIXED': os.environ.get('SQS_NEUTRAL_URL',
        f'https://sqs.{AWS_REGION}.amazonaws.com/{ACCOUNT_ID}/smart-inbox-neutral-messages')
}


def lambda_handler(event, context):
    """
    Main Lambda handler - entry point for S3 trigger.
    
    Args:
        event: S3 event containing bucket/key information
        context: Lambda context with runtime information
    
    Returns:
        dict: Response indicating success/failure
    
    Event Structure (S3):
    {
        "Records": [{
            "s3": {
                "bucket": {"name": "bucket-name"},
                "object": {"key": "object-key"}
            }
        }]
    }
    """
    print("🚀 Lambda function invoked!")
    print(f"📋 Event: {json.dumps(event, indent=2)}")
    
    # Process each record (usually just one for S3)
    results = []
    
    for record in event.get('Records', []):
        try:
            result = process_s3_record(record)
            results.append(result)
        except Exception as e:
            print(f"❌ Error processing record: {str(e)}")
            results.append({
                'status': 'error',
                'error': str(e)
            })
    
    return {
        'statusCode': 200,
        'body': json.dumps({
            'message': 'Processing complete',
            'results': results
        })
    }


def process_s3_record(record):
    """
    Processes a single S3 event record.
    
    Steps:
    1. Extract bucket name and object key from event
    2. Read the message content from S3
    3. Analyze sentiment using Comprehend
    4. Route to appropriate SQS queue
    5. Optionally move to processed folder
    """
    # Extract S3 information
    bucket = record['s3']['bucket']['name']
    key = urllib.parse.unquote_plus(record['s3']['object']['key'])
    
    print(f"📦 Processing file: s3://{bucket}/{key}")
    
    # Skip if not in inbox folder or if it's a folder marker
    if not key.startswith('inbox/') or key.endswith('/'):
        print(f"⏭️ Skipping: Not an inbox message")
        return {'status': 'skipped', 'reason': 'Not in inbox folder'}
    
    # Step 1: Read message from S3
    message_content = read_message_from_s3(bucket, key)
    
    if not message_content:
        return {'status': 'error', 'reason': 'Empty or unreadable message'}
    
    print(f"📄 Message content ({len(message_content)} chars):")
    print(f"   {message_content[:200]}...")  # Print first 200 chars
    
    # Step 2: Analyze sentiment
    sentiment_result = analyze_sentiment(message_content)
    
    print(f"🧠 Sentiment Analysis Result:")
    print(f"   Sentiment: {sentiment_result['sentiment']}")
    print(f"   Confidence: {sentiment_result['confidence']:.2%}")
    
    # Step 3: Route to appropriate SQS queue
    queue_result = route_to_queue(
        sentiment=sentiment_result['sentiment'],
        message_content=message_content,
        source_key=key,
        sentiment_scores=sentiment_result['scores']
    )
    
    # Step 4: Archive the processed message
    archive_message(bucket, key)
    
    return {
        'status': 'success',
        'source': f's3://{bucket}/{key}',
        'sentiment': sentiment_result['sentiment'],
        'confidence': sentiment_result['confidence'],
        'queue': queue_result['queue']
    }


def read_message_from_s3(bucket: str, key: str) -> str:
    """
    Reads message content from S3.
    
    Comprehend works best with:
    - Plain text (not HTML/JSON)
    - Up to 5,000 bytes per request
    
    For larger documents, you'd need to batch or use async APIs.
    """
    try:
        response = s3_client.get_object(Bucket=bucket, Key=key)
        content = response['Body'].read().decode('utf-8')
        
        # Truncate if too long (Comprehend limit)
        if len(content) > 5000:
            print(f"⚠️ Message truncated from {len(content)} to 5000 bytes")
            content = content[:5000]
        
        return content.strip()
        
    except Exception as e:
        print(f"❌ Error reading from S3: {str(e)}")
        return None


def analyze_sentiment(text: str) -> dict:
    """
    Analyzes text sentiment using Amazon Comprehend.
    
    Comprehend returns:
    - Sentiment: POSITIVE, NEGATIVE, NEUTRAL, or MIXED
    - SentimentScore: Confidence scores for each sentiment type
    
    Example response:
    {
        "Sentiment": "POSITIVE",
        "SentimentScore": {
            "Positive": 0.95,
            "Negative": 0.01,
            "Neutral": 0.03,
            "Mixed": 0.01
        }
    }
    """
    try:
        response = comprehend_client.detect_sentiment(
            Text=text,
            LanguageCode='en'  # Auto-detect with detect_dominant_language for production
        )
        
        sentiment = response['Sentiment']
        scores = response['SentimentScore']
        
        # Get confidence for the detected sentiment
        confidence = scores[sentiment.capitalize()]
        
        return {
            'sentiment': sentiment,
            'confidence': confidence,
            'scores': {
                'positive': scores['Positive'],
                'negative': scores['Negative'],
                'neutral': scores['Neutral'],
                'mixed': scores['Mixed']
            }
        }
        
    except Exception as e:
        print(f"❌ Error analyzing sentiment: {str(e)}")
        # Default to neutral if analysis fails
        return {
            'sentiment': 'NEUTRAL',
            'confidence': 0.0,
            'scores': {'positive': 0, 'negative': 0, 'neutral': 1, 'mixed': 0}
        }


def route_to_queue(sentiment: str, message_content: str, 
                   source_key: str, sentiment_scores: dict) -> dict:
    """
    Routes the message to the appropriate SQS queue based on sentiment.
    
    Message format includes:
    - Original message content
    - Sentiment analysis results
    - Metadata (source, timestamp)
    """
    queue_url = QUEUE_URLS.get(sentiment, QUEUE_URLS['NEUTRAL'])
    
    # Create enriched message
    message = {
        'content': message_content,
        'sentiment': {
            'detected': sentiment,
            'scores': sentiment_scores
        },
        'metadata': {
            'source': source_key,
            'processed_at': datetime.utcnow().isoformat(),
            'lambda_request_id': 'lambda-context-id'  # Would use context.aws_request_id
        }
    }
    
    try:
        response = sqs_client.send_message(
            QueueUrl=queue_url,
            MessageBody=json.dumps(message),
            MessageAttributes={
                'Sentiment': {
                    'DataType': 'String',
                    'StringValue': sentiment
                },
                'Source': {
                    'DataType': 'String',
                    'StringValue': source_key
                }
            }
        )
        
        print(f"✅ Message routed to {sentiment} queue")
        print(f"   Message ID: {response['MessageId']}")
        
        return {
            'queue': queue_url.split('/')[-1],
            'message_id': response['MessageId']
        }
        
    except Exception as e:
        print(f"❌ Error sending to SQS: {str(e)}")
        return {'queue': 'error', 'error': str(e)}


def archive_message(bucket: str, original_key: str):
    """
    Moves processed message from inbox/ to processed/ folder.
    
    This helps keep the inbox clean and provides an audit trail.
    """
    try:
        # Create new key in processed folder
        filename = original_key.split('/')[-1]
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        new_key = f"processed/{timestamp}_{filename}"
        
        # Copy to processed folder
        s3_client.copy_object(
            Bucket=bucket,
            CopySource={'Bucket': bucket, 'Key': original_key},
            Key=new_key
        )
        
        # Delete original
        s3_client.delete_object(Bucket=bucket, Key=original_key)
        
        print(f"📁 Archived message to: {new_key}")
        
    except Exception as e:
        print(f"⚠️ Error archiving message: {str(e)}")
        # Non-fatal - message was already processed


# For local testing
if __name__ == "__main__":
    # Simulate an S3 event
    test_event = {
        "Records": [{
            "s3": {
                "bucket": {"name": "antigravity-smart-inbox-575108947599"},
                "object": {"key": "inbox/test_message.txt"}
            }
        }]
    }
    
    result = lambda_handler(test_event, None)
    print(json.dumps(result, indent=2))
