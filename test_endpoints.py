import requests
import json
import time

base_url = "http://127.0.0.1:8000"

def test():
    # 1. Login
    print("Logging in...")
    login_res = requests.post(f"{base_url}/token", data={"username": "shivam1", "password": "Abc@12345"})
    print("Login status:", login_res.status_code)
    if login_res.status_code != 200:
        print(login_res.text)
        return
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Upload
    print("\nTesting Upload...")
    files = {'file': ('test.txt', b'hello world', 'text/plain')}
    upload_res = requests.post(
        f"{base_url}/api/v1/documents/upload", 
        headers=headers, 
        files=files,
        data={"department": "General", "tenant": "TenantA"}
    )
    print("Upload status:", upload_res.status_code)
    print("Upload response:", upload_res.text)

    # 3. Create Session
    print("\nTesting Chat Session...")
    sess_res = requests.post(f"{base_url}/api/v1/chat/sessions", headers=headers)
    print("Session status:", sess_res.status_code)
    if sess_res.status_code != 200:
        print(sess_res.text)
        return
    session_id = sess_res.json()["session_id"]
    
    # 4. Chat Stream
    print("\nTesting Chat Stream...")
    stream_payload = {"session_id": session_id, "message": "hello"}
    stream_res = requests.post(f"{base_url}/api/v1/chat/stream", headers=headers, json=stream_payload, stream=True)
    print("Stream status:", stream_res.status_code)
    for line in stream_res.iter_lines():
        if line:
            print("STREAM CHUNK:", line.decode("utf-8"))

if __name__ == "__main__":
    test()
