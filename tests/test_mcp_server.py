#!/usr/bin/env python3
"""Test MCP server by sending a tools/list request."""
import subprocess
import json
import sys

def test_mcp_server():
    """Start MCP server and test it."""
    print("Starting MCP server...")
    
    # Start the MCP server process
    proc = subprocess.Popen(
        [".venv/bin/python", "mcp_server.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1
    )
    
    try:
        # Send initialize request
        initialize_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "test-client", "version": "1.0.0"}
            }
        }
        
        print("Sending initialize request...")
        proc.stdin.write(json.dumps(initialize_request) + "\n")
        proc.stdin.flush()
        
        # Read response
        response = proc.stdout.readline()
        print(f"Initialize response: {response[:200]}...")
        
        # Send tools/list request
        tools_request = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list",
            "params": {}
        }
        
        print("\nSending tools/list request...")
        proc.stdin.write(json.dumps(tools_request) + "\n")
        proc.stdin.flush()
        
        # Read response
        response = proc.stdout.readline()
        tools_response = json.loads(response)
        
        if "result" in tools_response and "tools" in tools_response["result"]:
            tools = tools_response["result"]["tools"]
            print(f"\n✅ MCP Server is working! Found {len(tools)} tools:")
            for tool in tools:
                print(f"  - {tool['name']}")
            return True
        else:
            print(f"\n❌ Unexpected response: {tools_response}")
            return False
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        
        # Print stderr
        stderr = proc.stderr.read()
        if stderr:
            print(f"\nServer stderr:\n{stderr}")
        
        return False
        
    finally:
        proc.terminate()
        proc.wait(timeout=2)


if __name__ == "__main__":
    success = test_mcp_server()
    sys.exit(0 if success else 1)
