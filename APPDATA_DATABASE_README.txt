APP PACKAGING AND DATABASE NOTES

1. Run build_windows.bat on a Windows computer with Python 3.11 or 3.12 installed.
2. The build creates:
   dist\Intelligent Academic Schedule Platform.exe
3. The application's writable SQLite database is stored at:
   %APPDATA%\Intelligent Academic Schedule Platform\timetable.db
   Usually this resolves to:
   C:\Users\<username>\AppData\Roaming\Intelligent Academic Schedule Platform\timetable.db
4. The database is copied from the bundled starter database only on the first run. Later launches use the existing AppData database, so data is retained when the EXE is moved or updated.
5. Do not delete the AppData folder if you want to keep the saved faculty, classes, subjects, settings, and timetable data. Back up timetable.db before replacing the application.
6. Default seeded administrator credentials (if the database has no users):
   Username: admin
   Password: admin123
   Change the password after first login if the app provides that feature.
7. Build and test on Windows. A Windows executable is not produced by this script on Linux/macOS; run the BAT file on Windows.
