IF DB_ID(N'LibraryDB') IS NULL
    CREATE DATABASE LibraryDB;
GO
USE LibraryDB;
GO
IF OBJECT_ID(N'dbo.Books', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Books (
        BookID INT IDENTITY(1,1) PRIMARY KEY,
        Title NVARCHAR(200) NOT NULL,
        Author NVARCHAR(150) NOT NULL,
        PublicationYear INT NOT NULL
    );
    INSERT INTO dbo.Books (Title, Author, PublicationYear)
    VALUES (N'1984', N'George Orwell', 1949),
           (N'The Hobbit', N'J.R.R. Tolkien', 1937),
           (N'Pride and Prejudice', N'Jane Austen', 1813),
           (N'Frankenstein', N'Mary Shelley', 1818),
           (N'The Great Gatsby', N'F. Scott Fitzgerald', 1925);
END;
SELECT * FROM dbo.Books ORDER BY BookID;
