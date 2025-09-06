"""
GitHub Integration for IntelliQueue
Automatically imports issues, PRs, and creates intelligent tasks
"""

import asyncio
import aiohttp
import os
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import re
from urllib.parse import urlparse

from models import TaskPriority, TaskCreate
from ml_optimizer import TaskPriorityPredictor

class GitHubIntegration:
    """GitHub API integration for automatic task creation"""
    
    def __init__(self, token: Optional[str] = None):
        self.token = token or os.getenv("GITHUB_TOKEN")
        self.base_url = "https://api.github.com"
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "IntelliQueue-Bot/1.0"
        }
        
        if self.token:
            self.headers["Authorization"] = f"token {self.token}"
    
    async def validate_repository(self, repo_url: str) -> Dict[str, Any]:
        """Validate and extract repository information"""
        try:
            # Parse repository URL
            if repo_url.startswith("https://github.com/"):
                repo_path = repo_url.replace("https://github.com/", "").strip("/")
            else:
                repo_path = repo_url.strip("/")
            
            if "/" not in repo_path:
                raise ValueError("Invalid repository format. Use 'owner/repo' or full GitHub URL")
            
            owner, repo = repo_path.split("/", 1)
            
            # Validate repository exists and is accessible
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/repos/{owner}/{repo}"
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 404:
                        raise ValueError("Repository not found or not accessible")
                    elif response.status != 200:
                        raise ValueError(f"GitHub API error: {response.status}")
                    
                    repo_data = await response.json()
                    
            return {
                "owner": owner,
                "repo": repo,
                "full_name": repo_data["full_name"],
                "description": repo_data.get("description", ""),
                "language": repo_data.get("language", ""),
                "stars": repo_data.get("stargazers_count", 0),
                "url": repo_data["html_url"]
            }
            
        except Exception as e:
            raise ValueError(f"Repository validation failed: {str(e)}")
    
    async def fetch_issues(self, owner: str, repo: str, state: str = "open", 
                          labels: Optional[List[str]] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Fetch issues from GitHub repository"""
        try:
            params = {
                "state": state,
                "per_page": min(limit, 100),
                "sort": "updated",
                "direction": "desc"
            }
            
            if labels:
                params["labels"] = ",".join(labels)
            
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/repos/{owner}/{repo}/issues"
                async with session.get(url, headers=self.headers, params=params) as response:
                    if response.status != 200:
                        raise Exception(f"GitHub API error: {response.status}")
                    
                    issues_data = await response.json()
                    
            # Filter out pull requests (GitHub API includes PRs in issues)
            issues = [issue for issue in issues_data if "pull_request" not in issue]
            
            return issues
            
        except Exception as e:
            raise Exception(f"Failed to fetch issues: {str(e)}")
    
    async def fetch_pull_requests(self, owner: str, repo: str, state: str = "open", 
                                 limit: int = 50) -> List[Dict[str, Any]]:
        """Fetch pull requests from GitHub repository"""
        try:
            params = {
                "state": state,
                "per_page": min(limit, 100),
                "sort": "updated",
                "direction": "desc"
            }
            
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/repos/{owner}/{repo}/pulls"
                async with session.get(url, headers=self.headers, params=params) as response:
                    if response.status != 200:
                        raise Exception(f"GitHub API error: {response.status}")
                    
                    prs_data = await response.json()
                    
            return prs_data
            
        except Exception as e:
            raise Exception(f"Failed to fetch pull requests: {str(e)}")
    
    def analyze_issue_priority(self, issue: Dict[str, Any], predictor: TaskPriorityPredictor) -> TaskPriority:
        """Analyze GitHub issue and predict priority using ML + GitHub-specific rules"""
        
        # Extract information
        title = issue.get("title", "")
        body = issue.get("body", "") or ""
        labels = [label["name"].lower() for label in issue.get("labels", [])]
        comments_count = issue.get("comments", 0)
        created_at = datetime.fromisoformat(issue["created_at"].replace("Z", "+00:00"))
        age_days = (datetime.now().astimezone() - created_at).days
        
        # GitHub-specific priority indicators
        critical_indicators = [
            # Labels
            any(label in labels for label in [
                "critical", "urgent", "blocker", "p0", "high-priority",
                "bug", "security", "vulnerability", "breaking", "regression"
            ]),
            # Keywords in title/body
            any(keyword in title.lower() for keyword in [
                "critical", "urgent", "broken", "crash", "security", "vulnerability",
                "regression", "blocker", "down", "offline", "broken"
            ]),
            # High engagement
            comments_count > 10,
            # Recent and active
            age_days <= 1 and comments_count > 3
        ]
        
        high_indicators = [
            # Labels
            any(label in labels for label in [
                "high", "important", "p1", "enhancement", "feature"
            ]),
            # Keywords
            any(keyword in title.lower() for keyword in [
                "important", "feature", "improvement", "optimize", "performance"
            ]),
            # Moderate engagement
            comments_count > 5,
            # Recent
            age_days <= 3
        ]
        
        low_indicators = [
            # Labels
            any(label in labels for label in [
                "low", "documentation", "cleanup", "refactor", "nice-to-have", "question"
            ]),
            # Keywords
            any(keyword in title.lower() for keyword in [
                "documentation", "docs", "readme", "cleanup", "refactor", "typo"
            ]),
            # Old or low engagement
            age_days > 30 or comments_count == 0
        ]
        
        # Apply GitHub rules first
        if any(critical_indicators):
            github_priority = TaskPriority.CRITICAL
        elif any(high_indicators):
            github_priority = TaskPriority.HIGH
        elif any(low_indicators):
            github_priority = TaskPriority.LOW
        else:
            github_priority = TaskPriority.MEDIUM
        
        # Use ML prediction as secondary input
        try:
            # Estimate duration based on issue complexity
            body_length = len(body)
            estimated_duration = min(max(30, body_length // 10 + comments_count * 5), 480)
            
            ml_priority = predictor.predict_priority(title, body, estimated_duration)
            
            # Combine GitHub rules with ML (GitHub rules take precedence for critical/security)
            if github_priority == TaskPriority.CRITICAL:
                return TaskPriority.CRITICAL
            elif ml_priority == TaskPriority.CRITICAL and github_priority in [TaskPriority.HIGH, TaskPriority.CRITICAL]:
                return TaskPriority.CRITICAL
            elif github_priority == TaskPriority.HIGH or ml_priority == TaskPriority.HIGH:
                return TaskPriority.HIGH
            elif github_priority == TaskPriority.LOW and ml_priority == TaskPriority.LOW:
                return TaskPriority.LOW
            else:
                return TaskPriority.MEDIUM
                
        except Exception:
            # Fallback to GitHub-only analysis
            return github_priority
    
    def convert_issue_to_task(self, issue: Dict[str, Any], repo_info: Dict[str, Any], 
                             predictor: TaskPriorityPredictor) -> TaskCreate:
        """Convert GitHub issue to IntelliQueue task"""
        
        title = f"[{repo_info['repo']}] {issue['title']}"
        
        # Build description
        description_parts = [
            f"GitHub Issue #{issue['number']}",
            f"Repository: {repo_info['full_name']}",
            f"Author: {issue['user']['login']}",
            f"URL: {issue['html_url']}"
        ]
        
        if issue.get("labels"):
            labels_text = ", ".join([label["name"] for label in issue["labels"]])
            description_parts.append(f"Labels: {labels_text}")
        
        if issue.get("assignee"):
            description_parts.append(f"Assignee: {issue['assignee']['login']}")
        
        if issue.get("body"):
            description_parts.append(f"\nDescription:\n{issue['body'][:500]}...")
        
        description = "\n".join(description_parts)
        
        # Predict priority
        priority = self.analyze_issue_priority(issue, predictor)
        
        # Estimate duration based on issue complexity
        body_length = len(issue.get("body", ""))
        comments_count = issue.get("comments", 0)
        estimated_duration = min(max(30, body_length // 10 + comments_count * 5), 480)
        
        return TaskCreate(
            title=title,
            description=description,
            priority=priority,
            estimated_duration=estimated_duration
        )
    
    def convert_pr_to_task(self, pr: Dict[str, Any], repo_info: Dict[str, Any],
                          predictor: TaskPriorityPredictor) -> TaskCreate:
        """Convert GitHub pull request to IntelliQueue task"""
        
        title = f"[{repo_info['repo']}] Review PR: {pr['title']}"
        
        # Build description
        description_parts = [
            f"GitHub Pull Request #{pr['number']}",
            f"Repository: {repo_info['full_name']}",
            f"Author: {pr['user']['login']}",
            f"URL: {pr['html_url']}",
            f"Changes: +{pr.get('additions', 0)} -{pr.get('deletions', 0)}"
        ]
        
        if pr.get("labels"):
            labels_text = ", ".join([label["name"] for label in pr["labels"]])
            description_parts.append(f"Labels: {labels_text}")
        
        if pr.get("assignee"):
            description_parts.append(f"Assignee: {pr['assignee']['login']}")
        
        if pr.get("body"):
            description_parts.append(f"\nDescription:\n{pr['body'][:500]}...")
        
        description = "\n".join(description_parts)
        
        # PR priority logic (generally medium unless specified)
        title_text = f"{pr['title']} {pr.get('body', '')}"
        priority = predictor.predict_priority(title_text, description, 60)
        
        # Adjust for PR-specific factors
        changes = pr.get("additions", 0) + pr.get("deletions", 0)
        if changes > 1000:  # Large PR
            priority = TaskPriority.HIGH
        elif any(keyword in pr['title'].lower() for keyword in ['hotfix', 'critical', 'urgent', 'security']):
            priority = TaskPriority.CRITICAL
        
        # Estimate review time based on changes
        estimated_duration = min(max(15, changes // 20), 240)
        
        return TaskCreate(
            title=title,
            description=description,
            priority=priority,
            estimated_duration=estimated_duration
        )
    
    async def import_repository_tasks(self, repo_url: str, predictor: TaskPriorityPredictor,
                                    include_issues: bool = True, include_prs: bool = True,
                                    issue_labels: Optional[List[str]] = None,
                                    limit: int = 20) -> Dict[str, Any]:
        """Import tasks from a GitHub repository"""
        
        try:
            # Validate repository
            repo_info = await self.validate_repository(repo_url)
            owner = repo_info["owner"]
            repo = repo_info["repo"]
            
            tasks = []
            import_stats = {
                "repository": repo_info["full_name"],
                "issues_imported": 0,
                "prs_imported": 0,
                "total_tasks": 0,
                "errors": []
            }
            
            # Import issues
            if include_issues:
                try:
                    issues = await self.fetch_issues(owner, repo, labels=issue_labels, limit=limit//2)
                    
                    for issue in issues:
                        try:
                            task = self.convert_issue_to_task(issue, repo_info, predictor)
                            tasks.append(task)
                            import_stats["issues_imported"] += 1
                        except Exception as e:
                            import_stats["errors"].append(f"Issue #{issue.get('number', '?')}: {str(e)}")
                
                except Exception as e:
                    import_stats["errors"].append(f"Issues fetch failed: {str(e)}")
            
            # Import pull requests
            if include_prs:
                try:
                    prs = await self.fetch_pull_requests(owner, repo, limit=limit//2)
                    
                    for pr in prs:
                        try:
                            task = self.convert_pr_to_task(pr, repo_info, predictor)
                            tasks.append(task)
                            import_stats["prs_imported"] += 1
                        except Exception as e:
                            import_stats["errors"].append(f"PR #{pr.get('number', '?')}: {str(e)}")
                
                except Exception as e:
                    import_stats["errors"].append(f"PRs fetch failed: {str(e)}")
            
            import_stats["total_tasks"] = len(tasks)
            
            return {
                "success": True,
                "tasks": tasks,
                "stats": import_stats,
                "repository": repo_info
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "tasks": [],
                "stats": {"errors": [str(e)]}
            }

class GitHubWebhookHandler:
    """Handle GitHub webhooks for real-time task creation"""
    
    def __init__(self, github_integration: GitHubIntegration, predictor: TaskPriorityPredictor):
        self.github = github_integration
        self.predictor = predictor
    
    async def handle_issue_event(self, payload: Dict[str, Any]) -> Optional[TaskCreate]:
        """Handle GitHub issue webhook events"""
        
        action = payload.get("action")
        if action not in ["opened", "reopened"]:
            return None
        
        issue = payload.get("issue", {})
        repository = payload.get("repository", {})
        
        # Convert to task
        repo_info = {
            "owner": repository.get("owner", {}).get("login", ""),
            "repo": repository.get("name", ""),
            "full_name": repository.get("full_name", "")
        }
        
        return self.github.convert_issue_to_task(issue, repo_info, self.predictor)
    
    async def handle_pull_request_event(self, payload: Dict[str, Any]) -> Optional[TaskCreate]:
        """Handle GitHub pull request webhook events"""
        
        action = payload.get("action")
        if action not in ["opened", "reopened", "ready_for_review"]:
            return None
        
        pr = payload.get("pull_request", {})
        repository = payload.get("repository", {})
        
        # Skip draft PRs unless they're ready for review
        if pr.get("draft") and action != "ready_for_review":
            return None
        
        # Convert to task
        repo_info = {
            "owner": repository.get("owner", {}).get("login", ""),
            "repo": repository.get("name", ""),
            "full_name": repository.get("full_name", "")
        }
        
        return self.github.convert_pr_to_task(pr, repo_info, self.predictor)
    
    def verify_webhook_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        """Verify GitHub webhook signature"""
        import hmac
        import hashlib
        
        expected_signature = "sha256=" + hmac.new(
            secret.encode(), payload, hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(expected_signature, signature)

# Example usage functions
async def demo_github_integration():
    """Demo function showing GitHub integration capabilities"""
    
    print("🐙 GitHub Integration Demo")
    print("=" * 50)
    
    # Initialize components
    github = GitHubIntegration()
    predictor = TaskPriorityPredictor()
    
    # Example: Import from a popular repository
    repo_url = "microsoft/vscode"  # Example - would need actual access
    
    try:
        print(f"📥 Importing tasks from {repo_url}...")
        
        result = await github.import_repository_tasks(
            repo_url, 
            predictor,
            include_issues=True,
            include_prs=True,
            issue_labels=["bug", "feature-request"],
            limit=10
        )
        
        if result["success"]:
            stats = result["stats"]
            print(f"✅ Import successful!")
            print(f"   Repository: {stats['repository']}")
            print(f"   Issues imported: {stats['issues_imported']}")
            print(f"   PRs imported: {stats['prs_imported']}")
            print(f"   Total tasks: {stats['total_tasks']}")
            
            # Show sample tasks
            for i, task in enumerate(result["tasks"][:3]):
                print(f"\n📋 Task {i+1}:")
                print(f"   Title: {task.title}")
                print(f"   Priority: {task.priority.value}")
                print(f"   Duration: {task.estimated_duration} min")
        else:
            print(f"❌ Import failed: {result['error']}")
    
    except Exception as e:
        print(f"❌ Demo failed: {e}")

if __name__ == "__main__":
    asyncio.run(demo_github_integration())

