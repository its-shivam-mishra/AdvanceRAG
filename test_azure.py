import os
import asyncio
from dotenv import load_dotenv
from langchain_openai import AzureChatOpenAI

load_dotenv()

async def test_azure():
    print("Testing Azure OpenAI connection...")
    
    api_key = os.getenv("AZURE_OPENAI_API_KEY", "")
    endpoint = "https://aifoundry909.openai.azure.com/"
    api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
    deployment = "gpt-4.1"
    
    print(f"Endpoint: {endpoint}")
    print(f"Deployment: {deployment}")
    print(f"API Version: {api_version}")

    llm = AzureChatOpenAI(
        api_key=api_key,
        azure_endpoint=endpoint,
        api_version=api_version,
        azure_deployment=deployment,
        max_retries=0,
        timeout=10,
    )

    try:
        response = await llm.ainvoke("Hello, this is a test. Reply with 'OK'.")
        print("Success! Model replied:", response.content)
    except Exception as e:
        print("Error occurred:", str(e))

if __name__ == "__main__":
    asyncio.run(test_azure())
