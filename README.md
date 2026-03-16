# Hospital Appointment AI Bot

This project is a conversational AI chatbot for booking hospital appointments. It uses a Flask web server and a modular Python backend to interact with users, collect appointment details, and manage bookings.

## Features

- Conversational chatbot interface for patients
- Collects doctor, department, date, time, patient name, and phone number
- Handles natural language input and entity extraction
- Confirms booking details before finalizing appointments
- Modular codebase for easy extension

## Project Structure

```
.env
app.py
main.py
requirements.txt
data/
    doctors.json
    hospital_data.json
    knowledge_base.json
modules/
    chatbot_agent.py
    appointment_manager.py
    db_utils.py
scrapping/
static/
templates/
vectorstore/
```

- **app.py**: Flask web server, chatbot API, and booking logic
- **main.py**: Command-line interface for chatbot interaction
- **modules/**: Core logic for chatbot, appointment management, and database utilities
- **data/**: Sample data for doctors, hospital info, and knowledge base
- **static/** and **templates/**: Frontend assets and HTML templates

## Getting Started

### Prerequisites

- Python 3.8+
- pip
- PostgreSQL 

### Installation

1. Clone the repository:
    ```sh
    git clone https://github.com/yourusername/hospital-appointment-ai-bot.git
    cd hospital-appointment-ai-bot
    ```

2. Install dependencies:
    ```sh
    pip install -r requirements.txt
    ```

3. (Optional) Set up your `.env` file for environment variables.

4. Download PostgreSQL and run it locally

### Running the App

Start the Flask server:

```sh
python app.py
```

Visit [http://localhost:5000](http://localhost:5000) in your browser to interact with the chatbot.

### Command-Line Mode

You can also run the chatbot in the terminal:

```sh
python main.py
```

## Customization

- Add or update doctors and departments in `data/doctors.json` and `data/hospital_data.json`.
- Extend chatbot logic in `modules/chatbot_agent.py`.
- Modify booking logic in `modules/appointment_manager.py`.

## License

This project is licensed under the MIT License.

## Acknowledgements

- [Flask](https://flask.palletsprojects.com/)
- [dateutil](https://dateutil.readthedocs.io/)
- [PyTorch](https://pytorch.org/) (if used for NLP/AI)

---

*For questions or contributions, please open an issue or pull request.*
