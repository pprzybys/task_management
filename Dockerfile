# Use the official, lightweight Python image as the base
FROM python:3.11-slim

# Set environment variable to ensure Python output appears immediately in the terminal
ENV PYTHONUNBUFFERED 1

# Define the working directory inside the container
ENV APP_HOME /usr/src/app
WORKDIR $APP_HOME

# Copy the requirements file first to leverage Docker layer caching
# If requirements.txt doesn't change, these steps won't rerun.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code into the container
COPY . $APP_HOME

# The application runs on port 8000, so we expose it (informational only)
EXPOSE 8000

# The command to run the application using Uvicorn ASGI server
# We use the full path to the module: api.app:app
CMD ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000"]