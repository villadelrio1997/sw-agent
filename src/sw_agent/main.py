#!/usr/bin/env python3
"""Entry point for SW Agent - ReAct-based coding assistant."""

import argparse
import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv

from sw_agent.cli.repl import AgentREPL
from sw_agent.config.settings import Settings
from sw_agent.core.agent import CodingAgent
from sw_agent.core.llm import OllamaClient


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="SW Agent - AI coding assistant")
    parser.add_argument("--test", action="store_true", help="Test Ollama connection")
    parser.add_argument("--model", type=str, help="Override default model")
    parser.add_argument("--quiet", "-q", action="store_true", help="Suppress messages")
    parser.add_argument("query", nargs="?", help="Single query mode")
    return parser.parse_args()


async def test_connection(settings: Settings):
    """Test Ollama connection."""
    print("\n" + "=" * 50)
    print("🔧 Testing Ollama Connection")
    print("=" * 50)
    
    print(f"\n📡 Host: {settings.ollama_host}")
    print(f"🤖 Model: {settings.ollama_model}")
    
    client = OllamaClient(settings)
    
    print("\n💬 Sending test prompt...")
    response = await client.generate("Responde solo con: CONECTADO")
    
    if response and "CONECTADO" in response:
        print(f"✅ Connection successful!")
        print(f"📝 Response: {response}")
        return True
    else:
        print(f"❌ Connection failed: {response}")
        return False


async def run_query(agent: CodingAgent, query: str):
    """Run a single query."""
    print(f"\n🤖 Processing: {query}\n")
    final_answer, steps = await agent.process_with_react(query)
    print(f"\n✨ Answer:\n{final_answer}")


def main():
    """Main entry point."""
    args = parse_args()
    load_dotenv()
    
    try:
        settings = Settings.from_env()
        
        if args.model:
            settings.ollama_model = args.model
            
        if args.test:
            success = asyncio.run(test_connection(settings))
            sys.exit(0 if success else 1)
            
        if not args.quiet:
            print("🚀 Starting SW Agent...")
            
        llm_client = OllamaClient(settings)
        agent = CodingAgent(llm_client, settings)
        
        if args.query:
            asyncio.run(run_query(agent, args.query))
            return
            
        repl = AgentREPL(agent, settings)
        asyncio.run(repl.run())
        
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()