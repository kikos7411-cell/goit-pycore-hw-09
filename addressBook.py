from collections import UserDict
from datetime import datetime, date, timedelta
import pickle
from abc import ABC, abstractmethod


class AbstractView(ABC):
    @abstractmethod
    def show_message(self, message: str):
        pass

    @abstractmethod
    def show_record(self, record):
        pass

    @abstractmethod
    def show_all(self, records):
        pass
    @abstractmethod
    def show_commands(self, commands: dict):
        pass

class ConsoleView(AbstractView):
    def show_message(self, message: str):
        print(message)

    def show_record(self, record):
        
        phones = "; ".join(p.value for p in record.phones) if record.phones else "No phones"
        birthday = record.birthday.value if record.birthday else "Not set"
        print(f"Contact name: {record.name.value}, phones: {phones}, birthday: {birthday}")

    def show_all(self, records):
        if not records:
            print("Address book is empty.")
            return
        for rec in records:
            self.show_record(rec)

    def show_commands(self, commands: dict):
        print("Available commands:")
        for cmd, desc in commands.items():
            print(f"  {cmd} - {desc}")



def input_error(func):
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except KeyError:
            return "Enter user name."
        except ValueError:
            return "Give me name and phone please."
        except IndexError:
            return "Enter the argument for the command."
        except NameError:
            return "Contact not found."
        except AttributeError:
            return "Contact not found."
        
    return inner



class Field:
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)


class Name(Field):
    def __init__(self, value):
        if not value:
            raise ValueError("Name cannot be empty")
        super().__init__(value)


class Phone(Field):
    def __init__(self, value):
        if not value or not isinstance(value, str) or not value.isdigit() or len(value) != 10:
            raise ValueError("Phone must be a 10-digit string")
        super().__init__(value)


class Birthday(Field):
    def __init__(self, value):
        if not isinstance(value, str):
            raise ValueError("Birthday must be a string in format DD.MM.YYYY")
        try:
            datetime.strptime(value, "%d.%m.%Y")
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")
        super().__init__(value)


class Record:
    def __init__(self, name: str):
        self.name = Name(name)
        self.phones = []       
        self.birthday = None   

    def add_phone(self, phone):
        phone = Phone(phone)
        if phone not in self.phones:
            self.phones.append(phone)

    def add_birthday(self, birthday: str):
        self.birthday = Birthday(birthday)

    def find_phone(self, phone: str):
        for p in self.phones:
            if p.value == phone:
                return p
        return None

    def remove_phone(self, phone):
        p = self.find_phone(phone)
        if p.value == phone:
            self.phones.remove(p)
            return True
        return False

    def edit_phone(self, phone, new_p):
        p = self.find_phone(phone)
        if not p:
            raise ValueError("Old phone number not found")
        self.phones.remove(p)
        self.add_phone(new_p)
        return True

    def __str__(self):
        phones = '; '.join(p.value for p in self.phones) if self.phones else "No phones"
        birthday = self.birthday.value if self.birthday else "Not set"
        return f"Contact name: {self.name.value}, phones: {phones}, birthday: {birthday}"


class AddressBook(UserDict):
    def add_record(self, record: Record):
        self.data[record.name.value] = record

    def find(self, name: str):
        return self.data.get(name)

    def delete(self, name: str):
        if name in self.data:
            del self.data[name]

    def get_upcoming_birthdays(self, days=7):
        upcoming_birthdays = []
        today = date.today()

        for record in self.data.values():
            if not record.birthday:
                continue
            try:
                birthday = datetime.strptime(record.birthday.value, "%d.%m.%Y").date()
            except ValueError:
                continue
            birthday_this_year = birthday.replace(year=today.year)

            if birthday_this_year < today:
                birthday_this_year = birthday_this_year.replace(year=today.year + 1)

            days_until_birthday = (birthday_this_year - today).days

            if 0 <= days_until_birthday <= days:
                if birthday_this_year.weekday() >= 5:
                    birthday_this_year += timedelta(days=(7 - birthday_this_year.weekday()))
                upcoming_birthdays.append({
                    "name": record.name.value,
                    "congratulation_date": birthday_this_year.strftime("%d.%m.%Y")
                })
        return upcoming_birthdays



def save_data(book: AddressBook, filename="addressbook.pkl"):
    with open(filename, "wb") as f:
        pickle.dump(book, f)


def load_data(filename="addressbook.pkl"):
    try:
        with open(filename, "rb") as f:
            return pickle.load(f)
    except FileNotFoundError:
        return AddressBook()



@input_error
def add_contact(args, book, view):
    name, phone, *_ = args
    record = book.find(name)
    if not record:
        record = Record(name)
        book.add_record(record)
        view.show_message("Contact added.")
    else:
        view.show_message("Contact updated.")
    record.add_phone(phone)


@input_error
def change_contact(args, book, view):
    if len(args) != 3:
        return f'Error: You must enter a name, old number and new number.'
    name, phone, new_p = args
    record = book.find(name)
    
    record.edit_phone(phone, new_p)
    view.show_message("Contact updated.")


@input_error
def show_phones(args, book, view):
    name = args[0]
    record = book.find(name)
    
    phones = "; ".join(p.value for p in record.phones) 
    view.show_message(phones)


@input_error
def add_birthday(args, book, view):
    name, birthday = args
    record = book.find(name)
    
    record.add_birthday(birthday)
    view.show_message("Birthday added.")


@input_error
def show_birthday(args, book, view):
    name = args[0]
    record = book.find(name)
    
    if not record.birthday:
        view.show_message("Birthday not set.")
    else:
        view.show_message(record.birthday.value)


@input_error
def birthdays(args, book, view):
    
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        view.show_message(f"No birthdays in the next 7 days.")
        
    lines = [f"{item['name']}: {item['congratulation_date']}" for item in upcoming]
    view.show_message("\n".join(lines))


@input_error
def show_all(args, book, view):
    records = list(book.data.values())
    if not records:
        view.show_message("Address book is empty.")
        return
    view.show_all(records)



def parse_input(user_input):
    parts = user_input.strip().split()
    if not parts:
        return "", []
    command = parts[0].lower()
    args = parts[1:]
    return command, args


COMMANDS = {
    "add": "add <name> <phone>          — add contact or add phone to existing contact",
    "change": "change <name> <old_phone> <new_phone> — replace phone",
    "phone": "phone <name>               — show phones for contact",
    "all": "all                         — list all contacts",
    "add-birthday": "add-birthday <name> <DD.MM.YYYY> — set birthday",
    "show-birthday": "show-birthday <name>    — show birthday",
    "birthdays": "birthdays [days]          — show upcoming birthdays (default 7)",
    "help": "help                       — show available commands",
    "exit": "exit / close               — save and exit"
}



def main():
    view = ConsoleView()
    book = load_data()
    view.show_message("Welcome to the assistant bot!")
    view.show_message("Type 'help' to see available commands.")

    while True:
        user_input = input("Enter a command: ").strip()
        if not user_input:
            continue
        command, args = parse_input(user_input)

        if command in ("close", "exit"):
            save_data(book)
            view.show_message("Good bye!")
            break
        elif command == "help":
            view.show_commands(COMMANDS)
        elif command == "add":
            print(add_contact(args, book, view) or "")
        elif command == "change":
            print(change_contact(args, book, view) or "")
        elif command == "phone":
            print(show_phones(args, book, view) or "")
        elif command == "all":
            print(show_all(args, book, view) or "")
        elif command == "add-birthday":
            print(add_birthday(args, book, view) or "")
        elif command == "show-birthday":
            print(show_birthday(args, book, view) or "")
        elif command == "birthdays":
            print(birthdays(args, book, view) or "")
        else:
            view.show_message("Invalid command. Type 'help' to see commands.")


if __name__ == "__main__":
    main()
