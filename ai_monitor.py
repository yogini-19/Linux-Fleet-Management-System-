import requests
import json

# ================================
# YOUR SETTINGS
# ================================
from config import API_KEY
PROMETHEUS_URL = "http://127.0.0.1:9090"

# ================================
# THRESHOLDS
# ================================
CPU_THRESHOLD = 80
MEMORY_THRESHOLD = 80
DISK_THRESHOLD = 85

# ================================
# GET METRICS FROM PROMETHEUS
# ================================
def get_metric(query):
    try:
        response = requests.get(
            f"{PROMETHEUS_URL}/api/v1/query",
            params={"query": query}
        )
        data = response.json()
        results = data["data"]["result"]
        return results
    except:
        return []

# ================================
# ASK CLAUDE AI
# ================================
def ask_claude(metric_name, value, node):
    prompt = f"""
    You are a Linux system expert.
    
    Node: {node}
    Metric: {metric_name}
    Current Value: {value}%
    
    This value has crossed the safe threshold.
    
    Please provide:
    1. Most likely REASON for this high usage
    2. Exact Linux COMMANDS to fix it
    3. How to PREVENT it in future
    
    Keep answer short and clear.
    """
    
    response = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        },
        json={
            "model": "claude-sonnet-4-6",
            "max_tokens": 1000,
            "messages": [
                {"role": "user", "content": prompt}
            ]
        }
    )
    
    result = response.json()
    return result["content"][0]["text"]

# ================================
# CHECK ALL NODES
# ================================
def check_alerts():
    print("\n" + "="*50)
    print("🔍 AI FLEET MONITORING SYSTEM")
    print("="*50)
    
    # Check CPU
    cpu_results = get_metric(
        '100 - (avg by(instance)(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)'
    )
    
    for result in cpu_results:
        node = result["metric"]["instance"]
        value = float(result["value"][1])
        value = round(value, 2)
        
        print(f"\n📊 Node: {node}")
        print(f"   CPU Usage: {value}%")
        
        if value > CPU_THRESHOLD:
            print(f"   ⚠️  ALERT! CPU crossed {CPU_THRESHOLD}%")
            print(f"\n🤖 Asking Claude AI for help...")
            suggestion = ask_claude("CPU Usage", value, node)
            print(f"\n💡 AI Suggestion:\n{suggestion}")
        else:
            print(f"   ✅ CPU is Normal")
    
    # Check Memory
    memory_results = get_metric(
        '100 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes * 100)'
    )
    
    for result in memory_results:
        node = result["metric"]["instance"]
        value = float(result["value"][1])
        value = round(value, 2)
        
        print(f"\n📊 Node: {node}")
        print(f"   Memory Usage: {value}%")
        
        if value > MEMORY_THRESHOLD:
            print(f"   ⚠️  ALERT! Memory crossed {MEMORY_THRESHOLD}%")
            print(f"\n🤖 Asking Claude AI for help...")
            suggestion = ask_claude("Memory Usage", value, node)
            print(f"\n💡 AI Suggestion:\n{suggestion}")
        else:
            print(f"   ✅ Memory is Normal")

    # Check Disk
    disk_results = get_metric(
        '100 - (node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"} * 100)'
    )
    
    for result in disk_results:
        node = result["metric"]["instance"]
        value = float(result["value"][1])
        value = round(value, 2)
        
        print(f"\n📊 Node: {node}")
        print(f"   Disk Usage: {value}%")
        
        if value > DISK_THRESHOLD:
            print(f"   ⚠️  ALERT! Disk crossed {DISK_THRESHOLD}%")
            print(f"\n🤖 Asking Claude AI for help...")
            suggestion = ask_claude("Disk Usage", value, node)
            print(f"\n💡 AI Suggestion:\n{suggestion}")
        else:
            print(f"   ✅ Disk is Normal")

    print("\n" + "="*50)
    print("✅ Check Complete!")
    print("="*50)

check_alerts()