from cmd_utils import run_cmd

inp = input("Enter command (ping or ipconfig): ").strip().lower()

output = run_cmd(inp)
print(output)