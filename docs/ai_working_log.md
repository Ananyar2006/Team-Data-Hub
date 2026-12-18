## Day 1 – API integration

### How I used AI

I used AI to understand REST APIs, compare data providers, develop reusable collection functions and learn automated testing using pytest and mocking.

### Instructions given to AI

I asked to explain the purpose of each implementation, compare alternative approaches and keep the system suitable for maintenance by one developer.

### Verification to complete

- Execute each provider against its live API.
- Run the combined collection pipeline.
- Execute the automated tests and record the actual results.
- Review the implementation and explain its behaviour independently.

### Correction identified

Accessing the Google Cloud console alone does not confirm that cloud deployment is available. I checked the billing section and found that the project was not linked to a billing account.

### Day 2 – AI-Assisted Development

AI assisted with PostgreSQL schema design, Python storage functions, data transformation, Streamlit dashboard development and automated test creation.

During implementation, I executed the code locally, verified SQL query results, checked database relationships and tested the complete data workflow.

Issues identified during AI-assisted development:

1. The initial provider chart did not display the record distribution clearly. I verified the dashboard output and replaced it with a simpler Streamlit chart.
2. The original database constraints did not explicitly reject certain NULL values. These were identified during schema review and corrected using a migration and two additional regression tests.
3. The generated Streamlit code used a deprecated parameter, `use_container_width`. I replaced it with `width="stretch"` based on the terminal warning.

The complete test suite passed 116 tests after the database constraint corrections.
