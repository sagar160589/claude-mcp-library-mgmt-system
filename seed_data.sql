-- Categories (10)
INSERT INTO Categories (CategoryName) VALUES
('Fiction'),
('Non-Fiction'),
('Science'),
('History'),
('Biography'),
('Fantasy'),
('Mystery'),
('Romance'),
('Self-Help'),
('Technology');

-- Books (10) — CategoryID assumes the inserts above populated Categories 1-10 in that order
INSERT INTO Books (Title, Author, ISBN, CategoryID, TotalCopies, AvailableCopies) VALUES
('The Silent Orchard',       'Maria Kensington', '9780001112223', 1, 4, 4),
('Atomic Habits Rebuilt',    'Devon Marsh',       '9780002223334', 9, 6, 5),
('Quantum Horizons',         'Dr. Aiko Fujimori',  '9780003334445', 3, 3, 2),
('The Fall of Rome Revisited','Callum Ashworth',  '9780004445556', 4, 2, 2),
('Becoming a Cartographer',  'Nadia Solheim',      '9780005556667', 5, 5, 4),
('The Dragon''s Ledger',     'Torin Blackwood',    '9780006667778', 6, 7, 7),
('Shadows Over Elm Street',  'Priya Chandrasekar', '9780007778889', 7, 4, 3),
('A Promise in Autumn',      'Lucia Ferrante',     '9780008889990', 8, 5, 5),
('Deep Work Redux',          'Nathan Osei',        '9780009990001', 9, 6, 6),
('Clean Architecture Notes', 'Ingrid Vasquez',     '9780010001112', 10, 3, 3);

-- Members (10)
INSERT INTO Members (FullName, Email, Phone) VALUES
('Ethan Caldwell',   'ethan.caldwell@example.com',   '555-0101'),
('Sofia Marino',     'sofia.marino@example.com',     '555-0102'),
('Rajesh Nair',      'rajesh.nair@example.com',      '555-0103'),
('Hannah Whitfield', 'hannah.whitfield@example.com', '555-0104'),
('Liam O''Connor',   'liam.oconnor@example.com',     '555-0105'),
('Yuki Tanaka',      'yuki.tanaka@example.com',      '555-0106'),
('Grace Okafor',     'grace.okafor@example.com',     '555-0107'),
('Marcus Reilly',    'marcus.reilly@example.com',    '555-0108'),
('Elena Petrova',    'elena.petrova@example.com',    '555-0109'),
('Samuel Adeyemi',   'samuel.adeyemi@example.com',   '555-0110');
