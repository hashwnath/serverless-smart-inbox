"""
🚀 Master Setup Script - Deploy Complete Smart Inbox Infrastructure
====================================================================

This script runs all setup scripts in sequence to deploy the complete
Smart Inbox system. Run this once to set up everything!

Order of operations:
1. Create S3 bucket (inbox storage)
2. Create SQS queues (message routing)
3. Create IAM role (permissions)
4. Deploy Lambda function (processing logic)
5. Configure S3 trigger (event-driven activation)
"""

import subprocess
import sys
import os
import time

# Scripts to run in order
SETUP_SCRIPTS = [
    ("setup_s3.py", "📦 S3 Bucket Setup"),
    ("setup_sqs.py", "📬 SQS Queue Setup"),
    ("setup_iam.py", "🔐 IAM Role Setup"),
    ("setup_lambda.py", "⚡ Lambda Deployment"),
]


def run_script(script_name: str, description: str) -> bool:
    """
    Runs a setup script and captures output.
    """
    print(f"\n{'='*60}")
    print(f"🚀 {description}")
    print(f"   Running: {script_name}")
    print(f"{'='*60}\n")
    
    script_path = os.path.join(os.path.dirname(__file__), script_name)
    
    try:
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=False,
            text=True,
            cwd=os.path.dirname(__file__)
        )
        
        if result.returncode == 0:
            print(f"\n✅ {description} - COMPLETE")
            return True
        else:
            print(f"\n❌ {description} - FAILED")
            return False
            
    except Exception as e:
        print(f"\n❌ Error running {script_name}: {e}")
        return False


def main():
    """
    Main setup orchestrator.
    """
    print("\n" + "="*60)
    print("🚀 SMART INBOX - COMPLETE INFRASTRUCTURE DEPLOYMENT")
    print("="*60)
    print("""
    This script will set up the following AWS resources:
    
    1. 📦 S3 Bucket - For storing incoming messages
    2. 📬 SQS Queues - For routing by sentiment (positive/neutral/negative)
    3. 🔐 IAM Role - For Lambda execution permissions
    4. ⚡ Lambda Function - For sentiment analysis with Comprehend
    
    Estimated time: 2-3 minutes
    Estimated cost: ~$0.20-1.80
    """)
    
    input("Press Enter to start deployment...")
    
    start_time = time.time()
    success_count = 0
    
    for script, description in SETUP_SCRIPTS:
        if run_script(script, description):
            success_count += 1
        else:
            print(f"\n⚠️ Setup failed at: {description}")
            response = input("Continue with remaining steps? (y/n): ")
            if response.lower() != 'y':
                break
    
    elapsed = time.time() - start_time
    
    print("\n" + "="*60)
    print("📊 DEPLOYMENT SUMMARY")
    print("="*60)
    print(f"""
    ✅ Completed: {success_count}/{len(SETUP_SCRIPTS)} steps
    ⏱️  Time: {elapsed:.1f} seconds
    
    Resources Created:
    ------------------
    📦 S3 Bucket: antigravity-smart-inbox-575108947599
       └── inbox/ (incoming messages)
       └── processed/ (archived messages)
    
    📬 SQS Queues:
       └── smart-inbox-positive-messages
       └── smart-inbox-neutral-messages
       └── smart-inbox-negative-messages
    
    🔐 IAM Role: smart-inbox-lambda-role
    
    ⚡ Lambda: smart-inbox-sentiment-analyzer
       └── Trigger: S3 inbox/ prefix
    """)
    
    if success_count == len(SETUP_SCRIPTS):
        print("""
    🎉 SETUP COMPLETE! Your Smart Inbox is ready!
    
    To test the system:
    1. cd ../tests
    2. python test_pipeline.py
    
    Or upload a text file manually:
    aws s3 cp message.txt s3://antigravity-smart-inbox-575108947599/inbox/ --profile smart-inbox
        """)
    else:
        print("""
    ⚠️ Some steps failed. Please check the errors above and:
    1. Fix any issues
    2. Re-run this script (it will skip existing resources)
    
    Common issues:
    - IAM permissions: Make sure your user has required policies
    - Region: Verify you're using us-east-1
    - Credentials: Check aws configure --profile smart-inbox
        """)


if __name__ == "__main__":
    main()
