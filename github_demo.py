#!/usr/bin/env python3
"""
GitHub Integration Demo for IntelliQueue
Demonstrates automatic task creation from GitHub repositories
"""

import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from github_integration import GitHubIntegration, GitHubWebhookHandler
from ml_optimizer import TaskPriorityPredictor

async def demo_github_integration():
    """Comprehensive GitHub integration demo"""
    
    print("🐙 IntelliQueue GitHub Integration Demo")
    print("=" * 60)
    print("🚀 This demonstrates how IntelliQueue can automatically")
    print("   import and prioritize tasks from GitHub repositories!")
    print()
    
    # Initialize components
    github = GitHubIntegration()
    predictor = TaskPriorityPredictor()
    
    print("1️⃣ Initializing ML predictor...")
    print(f"   ✅ ML Model ready with {predictor.get_accuracy():.1%} accuracy")
    print()
    
    # Demo repository validation
    print("2️⃣ Repository Validation Demo")
    print("   Testing various repository formats...")
    
    test_repos = [
        "microsoft/vscode",
        "https://github.com/facebook/react",
        "invalid/nonexistent-repo-12345",
        "python/cpython"
    ]
    
    for repo in test_repos:
        try:
            print(f"   🔍 Validating: {repo}")
            repo_info = await github.validate_repository(repo)
            print(f"      ✅ Valid: {repo_info['full_name']} ({repo_info['language']}, {repo_info['stars']} stars)")
        except Exception as e:
            print(f"      ❌ Invalid: {str(e)}")
    print()
    
    # Demo issue analysis
    print("3️⃣ GitHub Issue Analysis Demo")
    print("   Showing how AI analyzes different types of issues...")
    
    sample_issues = [
        {
            "title": "CRITICAL: Authentication system down - users cannot login",
            "body": "The entire authentication system is failing. All users are locked out.",
            "labels": [{"name": "critical"}, {"name": "bug"}],
            "comments": 15,
            "created_at": "2024-01-15T10:00:00Z"
        },
        {
            "title": "Add dark mode support",
            "body": "Users have requested a dark mode option for better accessibility.",
            "labels": [{"name": "enhancement"}, {"name": "ui"}],
            "comments": 3,
            "created_at": "2024-01-10T14:30:00Z"
        },
        {
            "title": "Update README.md documentation",
            "body": "The installation instructions need to be updated with new dependencies.",
            "labels": [{"name": "documentation"}],
            "comments": 0,
            "created_at": "2024-01-05T09:15:00Z"
        },
        {
            "title": "Security vulnerability in login endpoint",
            "body": "Potential SQL injection vulnerability discovered in user authentication.",
            "labels": [{"name": "security"}, {"name": "vulnerability"}],
            "comments": 8,
            "created_at": "2024-01-16T16:45:00Z"
        }
    ]
    
    for issue in sample_issues:
        priority = github.analyze_issue_priority(issue, predictor)
        print(f"   📋 Issue: \"{issue['title'][:50]}...\"")
        print(f"      🎯 AI Priority: {priority.value.upper()}")
        print(f"      🏷️  Labels: {', '.join([l['name'] for l in issue['labels']])}")
        print(f"      💬 Comments: {issue['comments']}")
        print()
    
    # Demo task conversion
    print("4️⃣ Task Conversion Demo")
    print("   Converting GitHub issues to IntelliQueue tasks...")
    
    repo_info = {
        "owner": "example",
        "repo": "awesome-project", 
        "full_name": "example/awesome-project"
    }
    
    for i, issue in enumerate(sample_issues[:2], 1):
        issue["number"] = 100 + i
        issue["html_url"] = f"https://github.com/example/awesome-project/issues/{issue['number']}"
        issue["user"] = {"login": "developer123"}
        
        task = github.convert_issue_to_task(issue, repo_info, predictor)
        
        print(f"   🔄 Converting Issue #{issue['number']}:")
        print(f"      📝 Title: {task.title}")
        print(f"      🎯 Priority: {task.priority.value.upper()}")
        print(f"      ⏱️  Duration: {task.estimated_duration} minutes")
        print(f"      📄 Description: {task.description[:100]}...")
        print()
    
    # Demo webhook simulation
    print("5️⃣ Webhook Event Simulation")
    print("   Simulating real-time GitHub events...")
    
    webhook_handler = GitHubWebhookHandler(github, predictor)
    
    # Simulate new issue event
    issue_payload = {
        "action": "opened",
        "issue": {
            "number": 205,
            "title": "URGENT: Payment processing failure",
            "body": "Critical bug causing payment failures across all regions",
            "labels": [{"name": "critical"}, {"name": "bug"}, {"name": "payments"}],
            "user": {"login": "emergency-dev"},
            "html_url": "https://github.com/example/payments/issues/205",
            "created_at": "2024-01-16T18:30:00Z",
            "comments": 0
        },
        "repository": {
            "name": "payments",
            "full_name": "example/payments",
            "owner": {"login": "example"}
        }
    }
    
    print("   📥 New Issue Event Received:")
    webhook_task = await webhook_handler.handle_issue_event(issue_payload)
    if webhook_task:
        print(f"      ✅ Auto-created task: \"{webhook_task.title}\"")
        print(f"      🎯 AI Priority: {webhook_task.priority.value.upper()}")
        print(f"      ⏱️  Estimated: {webhook_task.estimated_duration} minutes")
    print()
    
    # Demo pull request event
    pr_payload = {
        "action": "opened",
        "pull_request": {
            "number": 156,
            "title": "Hotfix: Critical security patch",
            "body": "Emergency security fix for authentication bypass vulnerability",
            "labels": [{"name": "hotfix"}, {"name": "security"}],
            "user": {"login": "security-team"},
            "html_url": "https://github.com/example/security/pull/156",
            "additions": 45,
            "deletions": 12,
            "draft": False
        },
        "repository": {
            "name": "security",
            "full_name": "example/security", 
            "owner": {"login": "example"}
        }
    }
    
    print("   📥 New Pull Request Event Received:")
    webhook_task = await webhook_handler.handle_pull_request_event(pr_payload)
    if webhook_task:
        print(f"      ✅ Auto-created review task: \"{webhook_task.title[:60]}...\"")
        print(f"      🎯 AI Priority: {webhook_task.priority.value.upper()}")
        print(f"      ⏱️  Review time: {webhook_task.estimated_duration} minutes")
    print()
    
    # Final summary
    print("6️⃣ Integration Summary")
    print("   🎉 GitHub Integration Features Demonstrated:")
    print("   ✅ Repository validation and metadata extraction")
    print("   ✅ Intelligent issue priority classification")
    print("   ✅ Pull request analysis and review estimation")
    print("   ✅ Real-time webhook event processing")
    print("   ✅ ML-powered priority prediction for GitHub content")
    print("   ✅ Automatic task creation from development workflow")
    print()
    print("🚀 This integration makes IntelliQueue perfect for development teams!")
    print("   Teams can now automatically import their GitHub issues and PRs,")
    print("   with AI intelligently prioritizing based on content, labels, and context.")
    print()
    print("💡 For Google interviews, this demonstrates:")
    print("   • External API integration patterns")
    print("   • Webhook-based real-time processing") 
    print("   • Machine learning applied to developer workflows")
    print("   • Production-ready error handling and validation")
    print("   • Scalable event-driven architecture")

if __name__ == "__main__":
    asyncio.run(demo_github_integration())
