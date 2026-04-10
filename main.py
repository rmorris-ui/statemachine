"""
Interactive CLI simulator for the avionics-style power/mode state machine.

Commands:
  set <signal> <value>   Set a signal and auto-evaluate transitions
  step                   Manually evaluate transitions without changing signals
  status                 Show current state and all signal values
  history                Show the transition history for this session
  reset                  Reset to OFF with all signals cleared
  signals                List all valid signal names
  help                   Show this help text
  quit / exit            Exit the simulator
"""

import sys
from state_machine import StateMachine, State


HELP_TEXT = """
Commands:
  set <signal> <value>   Set a signal and auto-evaluate transitions
                         Examples:
                           set lv1_power 20
                           set active_command 1
                           set pbit_complete 1
  step                   Manually re-evaluate transitions (no signal change)
  status                 Show current state and all signal values
  history                Show transition history for this session
  reset                  Reset to OFF, clear all signals
  signals                List all valid signal names
  help                   Show this help
  quit / exit            Exit

"""


def print_transition(old: State, new: State) -> None:
    print(f"  ── Transition: {old.name} → {new.name}")


def run() -> None:
    sm = StateMachine()
    print("=" * 60)
    print("  Avionics State Machine Simulator")
    print("  Type 'help' for commands, 'quit' to exit")
    print("=" * 60)

    while True:
        try:
            raw = input(f"\n[{sm.state.name}] > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            sys.exit(0)

        if not raw:
            continue

        parts = raw.split()
        cmd = parts[0].lower()

        if cmd in ("quit", "exit"):
            print("Bye.")
            sys.exit(0)

        elif cmd == "help":
            print(HELP_TEXT)

        elif cmd == "signals":
            print("  Valid signal names:")
            for name in sm.signal_names():
                val = getattr(sm.signals, name)
                print(f"    {name:<35}  (current: {val})")

        elif cmd == "status":
            print(sm.status())

        elif cmd == "history":
            if not sm.history:
                print("  No transitions yet.")
            else:
                for i, (frm, to) in enumerate(sm.history, 1):
                    print(f"  {i:3}. {frm.name} → {to.name}")

        elif cmd == "reset":
            sm.__init__()
            print("  Reset to OFF. All signals cleared.")

        elif cmd == "step":
            result = sm.step()
            if result:
                print_transition(*result)
            else:
                print("  No transition triggered.")

        elif cmd == "set":
            if len(parts) < 3:
                print("  Usage: set <signal> <value>")
                continue
            signal_name = parts[1]
            value_str = parts[2]
            try:
                sm.set_signal(signal_name, value_str)
                print(f"  {signal_name} = {getattr(sm.signals, signal_name)}")
            except ValueError as e:
                print(f"  Error: {e}")
                continue

            # Auto-step after every set
            result = sm.step()
            if result:
                print_transition(*result)
            else:
                print("  No transition triggered.")

        else:
            print(f"  Unknown command: '{cmd}'. Type 'help' for commands.")


if __name__ == "__main__":
    run()
