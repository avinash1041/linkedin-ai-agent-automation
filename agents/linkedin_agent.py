"""
agents/linkedin_agent.py
LangGraph agent that researches a topic and writes a LinkedIn post.
"""

import random
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate


# ── State ────────────────────────────────────────────────────────────────────

class AgentState(TypedDict):
    topic: str
    research_notes: str
    draft_post: str
    final_post: str
    hashtags: str
    error: str


# ── Topics pool (rotated daily) ───────────────────────────────────────────────

AI_TOPICS = [
    "LangGraph multi-agent systems and how they improve reliability",
    "RAG (Retrieval-Augmented Generation) architecture best practices",
    "Why AI apps fail in production and how to fix them",
    "LLM fine-tuning vs prompt engineering — when to use which",
    "Building FastAPI backends for AI agents",
    "CrewAI vs LangGraph — choosing the right framework",
    "Vector databases explained for AI engineers",
    "AI agent memory: short-term vs long-term strategies",
    "Structured outputs in LLMs — why they matter for production",
    "From chatbot to AI agent — the architecture shift",
    "Model evaluation techniques every AI engineer should know",
    "Groq API — why speed matters in LLM applications",
    "Agentic workflows: nodes, edges, and state machines",
    "Prompt engineering patterns that actually work in 2025",
    "AI observability — how to debug your LLM pipelines",
    "Tool use in LLMs — function calling deep dive",
    "Building production-grade RAG with re-ranking",
    "LLM hallucinations — root causes and mitigation strategies",
    "AI system design interview questions for 2025",
    "MCP (Model Context Protocol) — the future of AI integrations",
    "Semantic search vs keyword search — building hybrid systems",
    "Multi-modal AI agents — combining vision and text",
    "AI cost optimization — reducing LLM API spend by 80%",
    "LangChain LCEL — the composable way to build chains",
    "Graph RAG — knowledge graphs meet retrieval augmented generation",
]


def get_daily_topic() -> str:
    """Pick a topic — rotates through the list based on day of year."""
    import datetime
    day_of_year = datetime.datetime.now().timetuple().tm_yday
    return AI_TOPICS[day_of_year % len(AI_TOPICS)]


# ── LLM ──────────────────────────────────────────────────────────────────────

def get_llm():
    import os
    return ChatGroq(
        model="llama-3.3-70b-versatile",
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=0.8,
        max_tokens=2048,
    )


# ── Nodes ────────────────────────────────────────────────────────────────────

def research_node(state: AgentState) -> AgentState:
    """Agent researches the topic and creates talking points."""
    llm = get_llm()
    topic = state["topic"]

    prompt = f"""You are an AI research assistant. Your job is to generate rich, insightful talking points about the following AI topic for a LinkedIn post.

Topic: {topic}

Generate:
1. The core problem this topic solves
2. 3-4 key technical insights (with real examples)
3. A common mistake developers make
4. One surprising or counter-intuitive fact
5. A practical takeaway engineers can use TODAY

Be specific, technical, and insightful. Avoid generic fluff.
"""
    response = llm.invoke([HumanMessage(content=prompt)])
    return {**state, "research_notes": response.content}


def write_draft_node(state: AgentState) -> AgentState:
    """Agent writes the LinkedIn post draft."""
    llm = get_llm()

    prompt = f"""You are an expert LinkedIn content creator specializing in AI and software engineering.

Using these research notes, write a high-engagement LinkedIn post:

RESEARCH NOTES:
{state['research_notes']}

TOPIC: {state['topic']}

RULES FOR THE POST:
- Start with a BOLD hook (1-2 lines max) that stops the scroll
- Use short paragraphs (1-3 lines each)
- Use line breaks generously for readability
- Include a personal insight or "from experience" moment
- Add a controversial or thought-provoking question at the end
- Use emojis SPARINGLY — max 5, only where they add value
- Length: 150-250 words (sweet spot for LinkedIn algorithm)
- NO generic phrases like "In today's fast-paced world" or "Game changer"
- End with a clear call to action (question to drive comments)

Write ONLY the post text. No preamble. No "Here's the post:" header.
"""
    response = llm.invoke([HumanMessage(content=prompt)])
    return {**state, "draft_post": response.content}


def refine_post_node(state: AgentState) -> AgentState:
    """Agent reviews and polishes the draft."""
    llm = get_llm()

    prompt = f"""You are a LinkedIn content editor. Review and improve this draft post for maximum engagement.

DRAFT:
{state['draft_post']}

IMPROVEMENTS TO MAKE:
1. Make the opening hook even stronger if needed
2. Ensure each paragraph is punchy and scannable
3. Check the CTA at the end drives real discussion
4. Remove any corporate fluff or filler words
5. Ensure it feels like a real engineer sharing genuine experience

Return ONLY the improved post. No commentary.
"""
    response = llm.invoke([HumanMessage(content=prompt)])
    return {**state, "final_post": response.content}


def generate_hashtags_node(state: AgentState) -> AgentState:
    """Agent generates optimized hashtags."""
    llm = get_llm()

    prompt = f"""Generate exactly 10-12 LinkedIn hashtags for this post about: {state['topic']}

Mix of:
- 3 broad hashtags (high reach): e.g. #AI #MachineLearning
- 4 medium hashtags: e.g. #LangGraph #AIAgents  
- 3-5 niche hashtags: e.g. #RAGArchitecture #LLMEngineering

Return ONLY the hashtags on one line, space-separated. Nothing else.
"""
    response = llm.invoke([HumanMessage(content=prompt)])
    return {**state, "hashtags": response.content.strip()}


# ── Graph ────────────────────────────────────────────────────────────────────

def build_agent():
    graph = StateGraph(AgentState)

    graph.add_node("research", research_node)
    graph.add_node("write_draft", write_draft_node)
    graph.add_node("refine_post", refine_post_node)
    graph.add_node("generate_hashtags", generate_hashtags_node)

    graph.set_entry_point("research")
    graph.add_edge("research", "write_draft")
    graph.add_edge("write_draft", "refine_post")
    graph.add_edge("refine_post", "generate_hashtags")
    graph.add_edge("generate_hashtags", END)

    return graph.compile()


def run_agent(topic: str = None) -> dict:
    """Run the full agent pipeline and return the result."""
    if not topic:
        topic = get_daily_topic()

    agent = build_agent()
    initial_state = AgentState(
        topic=topic,
        research_notes="",
        draft_post="",
        final_post="",
        hashtags="",
        error="",
    )

    result = agent.invoke(initial_state)
    return {
        "topic": result["topic"],
        "post": result["final_post"],
        "hashtags": result["hashtags"],
        "full_content": f"{result['final_post']}\n\n{result['hashtags']}",
    }
