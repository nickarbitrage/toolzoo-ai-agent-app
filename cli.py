"""Entry point for the Mini ToolZoo AI Assistant CLI."""
from ai.router import route
from ai.executor import execute
from config import DEBUG


def main():
    """Run an infinite CLI loop where the user types commands."""
    print("=" * 50)
    print("  Mini ToolZoo AI Assistant (LLM Router)")
    print("=" * 50)
    print("Just type what you want — the AI router decides which tool to use.")
    print("Tools: idea_generator, summary, translator, analyzer, chat")
    print("Type 'exit' to quit")
    print()

    while True:
        try:
            user_input = input(">>> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit"):
            print("Goodbye!")
            break

        if user_input.lower() == "history":
            from history import show_history
            print(show_history())
            continue

        if DEBUG:
            print(f"[DEBUG] Input: {user_input}")

        # New flow: route → execute
        decision = route(user_input)
        result = execute(decision)
        print(result)
        print()


if __name__ == "__main__":
    main()
