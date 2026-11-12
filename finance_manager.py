import json
import math
import os

DATA_FILE = "transactions.json"

def load_transactions():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as file:
                return json.load(file)
        except json.JSONDecodeError:
            print("Warning: Data file was empty or corrupted. Starting with an empty list.")
            return []
    return []

def save_transactions():
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(transactions, file, indent=4)

transactions = load_transactions()

def add_transaction():
    while True:
        try:
            amount = float(input("Enter amount: "))
            if not math.isfinite(amount) or amount <= 0:
                print("Amount must be a valid positive number. Please try again.")
                continue
            break
        except ValueError:
            print("Invalid input. Please enter a numeric amount.")

    while True:
        transaction_type = input("Enter type (Income/Expense): ").strip().capitalize()
        if transaction_type in ["Income", "Expense"]:
            break
        print("Invalid type. Please enter 'Income' or 'Expense'.")

    category = input("Enter category: ").strip()
    while not category:
        print("Category cannot be empty.")
        category = input("Enter category: ").strip()

    description = input("Enter description: ").strip()

    transaction = {
        "amount": amount,
        "type": transaction_type,
        "category": category,
        "description": description
    }

    transactions.append(transaction)
    save_transactions()
    print("Transaction added successfully!")

def view_transactions():
    if not transactions:
        print("No transactions found.")
    else:
        for index, transaction in enumerate(transactions, start=1):
            print(f"{index}. Amount: ₹{transaction['amount']:,.2f} | Type: {transaction['type']} | Category: {transaction['category']} | Description: {transaction['description']}")

def search_transactions():
    if not transactions:
        print("No transactions found to search.")
        return

    search_category = input("Enter category to search: ").strip()
    while not search_category:
        print("Category cannot be empty.")
        search_category = input("Enter category to search: ").strip()

    while True:
        type_filter = input("Filter by type (Income/Expense/All or press Enter for All): ").strip().capitalize()
        if type_filter in ["", "All", "Income", "Expense"]:
            if type_filter == "All":
                type_filter = ""
            break
        print("Invalid filter. Please enter 'Income', 'Expense', 'All', or press Enter.")

    matches = []
    matched_income = 0
    matched_expenses = 0

    for transaction in transactions:
        category_matches = transaction["category"].strip().lower() == search_category.lower()
        type_matches = (not type_filter) or (transaction["type"] == type_filter)

        if category_matches and type_matches:
            matches.append(transaction)
            if transaction["type"] == "Income":
                matched_income += transaction["amount"]
            elif transaction["type"] == "Expense":
                matched_expenses += transaction["amount"]

    if not matches:
        print(f"\nNo matching transactions found for category '{search_category}'.")
        return

    filter_label = f" ({type_filter})" if type_filter else " (All)"
    print(f"\nSearch results: {search_category.capitalize()}{filter_label}")
    for item in matches:
        desc = item["description"] if item["description"] else "(No description)"
        print(f"- {desc} [{item['type']}]: ₹{item['amount']:,.2f}")

    if type_filter == "Income":
        print(f"\nTotal Matching Income: ₹{matched_income:,.2f}")
    elif type_filter == "Expense":
        print(f"\nTotal Matching Expenses: ₹{matched_expenses:,.2f}")
    else:
        net_total = matched_income - matched_expenses
        print(f"\nMatching Income:   ₹{matched_income:,.2f}")
        print(f"Matching Expenses: ₹{matched_expenses:,.2f}")
        print(f"Net Total:         ₹{net_total:,.2f}")

def edit_transaction():
    if not transactions:
        print("No transactions found to edit.")
        return

    print("\nSelect a transaction to edit:")
    view_transactions()

    while True:
        try:
            choice = int(input("\nEnter the serial number to edit (or 0 to cancel): "))
            if choice == 0:
                print("Edit cancelled.")
                return
            if 1 <= choice <= len(transactions):
                transaction = transactions[choice - 1]
                break
            else:
                print(f"Invalid number. Please choose between 1 and {len(transactions)}.")
        except ValueError:
            print("Invalid input. Please enter a valid number.")

    print("\nPress Enter to keep the current value.")

    while True:
        amount_input = input(f"Enter new amount (current: ₹{transaction['amount']:,.2f}): ").strip()
        if not amount_input:
            break
        try:
            new_amount = float(amount_input)
            if not math.isfinite(new_amount) or new_amount <= 0:
                print("Amount must be a valid positive number. Please try again.")
                continue
            transaction["amount"] = new_amount
            break
        except ValueError:
            print("Invalid input. Please enter a numeric amount.")

    while True:
        type_input = input(f"Enter new type (Income/Expense) (current: {transaction['type']}): ").strip().capitalize()
        if not type_input:
            break
        if type_input in ["Income", "Expense"]:
            transaction["type"] = type_input
            break
        print("Invalid type. Please enter 'Income' or 'Expense'.")

    category_input = input(f"Enter new category (current: {transaction['category']}): ").strip()
    if category_input:
        transaction["category"] = category_input

    description_input = input(f"Enter new description (current: {transaction['description']}): ").strip()
    if description_input:
        transaction["description"] = description_input

    save_transactions()
    print("Transaction updated successfully!")

def delete_transaction():
    if not transactions:
        print("No transactions found to delete.")
        return

    print("\nSelect a transaction to delete:")
    view_transactions()

    while True:
        try:
            choice = int(input("\nEnter the serial number to delete (or 0 to cancel): "))
            if choice == 0:
                print("Deletion cancelled.")
                return
            if 1 <= choice <= len(transactions):
                removed = transactions.pop(choice - 1)
                save_transactions()
                print(f"Deleted: {removed['description']} (₹{removed['amount']:,.2f})")
                break
            else:
                print(f"Invalid number. Please choose between 1 and {len(transactions)}.")
        except ValueError:
            print("Invalid input. Please enter a valid number.")

def show_summary():
    total_income = 0
    total_expenses = 0

    for transaction in transactions:
        if transaction["type"] == "Income":
            total_income += transaction["amount"]
        elif transaction["type"] == "Expense":
            total_expenses += transaction["amount"]

    balance = total_income - total_expenses

    print("\nFinancial Summary")
    print(f"Total Income: ₹{total_income:,.2f}")
    print(f"Total Expenses: ₹{total_expenses:,.2f}")
    print(f"Current Balance: ₹{balance:,.2f}")

def main():
    while True:
        print("\nPersonal Finance Manager")
        print("MAIN MENU\n")
        print("1. Add Transaction\n")
        print("2. View Transactions\n")
        print("3. Show Financial Summary\n")
        print("4. Search Transactions\n")
        print("5. Edit Transaction\n")
        print("6. Delete Transaction\n")
        print("7. Exit\n")

        choice = input("Choose an option (1–7): ")

        if choice == "1":
            add_transaction()
        elif choice == "2":
            view_transactions()
        elif choice == "3":
            show_summary()
        elif choice == "4":
            search_transactions()
        elif choice == "5":
            edit_transaction()
        elif choice == "6":
            delete_transaction()
        elif choice == "7":
            print("Exiting Personal Finance Manager. Goodbye!")
            break
        else:
            print("Invalid choice. Please enter a number between 1 and 7.")

if __name__ == "__main__":
    main()
