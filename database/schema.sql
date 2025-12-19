-- schema.sql
-- Tüm tabloların CREATE komutları bu dosyada toplanır.


-- ----------------------------------------------------
-- 1. Muhammet Ali, SORUMLULUK ALANI: Country ve Country_Film Tabloları
-- ----------------------------------------------------
CREATE TABLE Country (
    country_id INT PRIMARY KEY AUTO_INCREMENT,
    population BIGINT,
    continent VARCHAR(50),
    development_level VARCHAR(50),
    country_code VARCHAR(100) NOT NULL UNIQUE,
    location_link VARCHAR(500)
);


-- ----------------------------------------------------
-- 2. Muhammet Emir Yüce, SORUMLULUK ALANI: Director Tablosu
-- ----------------------------------------------------
CREATE TABLE Director (
    -- Primary Key
    director_id INT PRIMARY KEY AUTO_INCREMENT,
    
    -- Foreign Key
    country_id INT NOT NULL,

    -- Non Key Fields
    director_name VARCHAR(255) NOT NULL,
    director_birthdate DATE, -- Varsayım: NULL olabilir
    member_of_dca BOOLEAN,   

    -- References
    FOREIGN KEY (country_id) REFERENCES Country(country_id)
);


-- ----------------------------------------------------------------------------
-- 3. Ahmet Faruk Taşkesen, SORUMLULUK ALANI: Actor Tablosu, Film-Actor Tablosu
-- ----------------------------------------------------------------------------
CREATE TABLE Actor 
(
    -- Primary Key
    actor_id INT PRIMARY KEY AUTO_INCREMENT,

    -- Foreign Key
    country_id INT NOT NULL,

    -- Non Key
    actor_name VARCHAR(255) NOT NULL,
    actor_facebook_like INT,
    actor_birthdate DATE,

    -- References
    FOREIGN KEY (country_id) REFERENCES Country(country_id)
);



-- --------------------------------------------------------------
-- 4. Demirel Muhammed , SORUMLULUK ALANI: Reviewer Tablosu
-- --------------------------------------------------------------
CREATE TABLE Reviewer
(
    -- Priamary Key
    reviewer_id INT PRIMARY KEY,

    -- Foreing Key
    country_id INT NOT NULL,

    -- Non Key
    reviewer_birthdate DATE NOT NULL,
    gender VARCHAR(10) NOT NULL,
    education_level VARCHAR(30) NOT NULL,

    -- References
    FOREIGN KEY (country_id) REFERENCES Country(country_id)
);

-- ----------------------------------------------------
-- 5. Ahmed Said Gülşen, SORUMLULUK ALANI: Film Tablosu
-- ----------------------------------------------------
CREATE TABLE Film (
    -- Birincil Anahtar (Primary Key)
    film_id INT PRIMARY KEY AUTO_INCREMENT,

    -- Yabancı Anahtarlar (Foreign Keys)
    director_id INT NOT NULL,
    country_id INT NOT NULL,

    -- Non-Key (Veri Alanları)
    title VARCHAR(255) NOT NULL,
    year INT NOT NULL,
    runtime INT,
    content_rating VARCHAR(10),
    budget BIGINT,
    gross BIGINT,
    profit BIGINT, 
    imdb_rating DECIMAL(3, 1),
    meta_critic INT,
    average_rating DECIMAL(3, 1),
    
    -- Kısıtlamalar (Constraints)
    -- Çalışma süresi sıfırdan büyük olmalı
    CHECK (runtime > 0), 
    -- IMDb puanı 0 ile 10 arasında olmalı
    CHECK (imdb_rating BETWEEN 0.0 AND 10.0), 
    -- Film adı ve yılı kombinasyonu benzersiz olmalı (aynı yıl aynı isimde film olmamalı)
    UNIQUE KEY unique_film_title_year (title, year),

    -- İlişkiler (Foreign Key Tanımları)
    FOREIGN KEY (director_id) REFERENCES Director(director_id),
    FOREIGN KEY (country_id) REFERENCES Country(country_id)
);



-- ----------------------------------------------------
-- Film-Reviewer Tablosu (Ara Tablo)
-- ----------------------------------------------------
CREATE TABLE film_reviewer(
    reviewer_id INT,
    film_id INT,

    --  tekrar eden film eleştirmen ikililerini engeller
    PRIMARY KEY (reviewer_id, film_id),

    -- References
    FOREIGN KEY (reviewer_id) REFERENCES Reviewer(reviewer_id),
    -- Film tablosunun önceden oluşturulmuş olması gerekir.
    FOREIGN KEY (film_id) REFERENCES Film(film_id)
);




-- ----------------------------------------------------
-- Film-Actor Tablosu
-- ----------------------------------------------------
CREATE TABLE film_actor
(
    film_id INT NOT NULL,
    actor_id INT NOT NULL,

    PRIMARY KEY (film_id, actor_id),

    -- References
    FOREIGN KEY (film_id) REFERENCES Film(film_id),
    FOREIGN KEY (actor_id) REFERENCES Actor(actor_id)
);


-- -----------------------------------------------------
-- Director_Film Tablosu
-- -----------------------------------------------------
CREATE TABLE director_film (
    film_id INT NOT NULL,
    director_id INT NOT NULL,
    
    PRIMARY KEY (film_id, director_id),
    
    -- References 
    FOREIGN KEY (film_id) REFERENCES Film(film_id),
    FOREIGN KEY (director_id) REFERENCES Director(director_id)
);



-- ----------------------------------------------------
-- Country_Film Tablosu - Muhammet Ali'nin sorumluluğu
-- ----------------------------------------------------
CREATE TABLE Country_Film (
    country_id INT NOT NULL,
    film_id INT NOT NULL,
    
    PRIMARY KEY (country_id, film_id),
    
    -- References
    FOREIGN KEY (country_id) REFERENCES Country(country_id),
    FOREIGN KEY (film_id) REFERENCES Film(film_id)
);


-- ----------------------------------------------------
-- Authentication User Table
-- ----------------------------------------------------
CREATE TABLE User (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) DEFAULT 'user' -- 'admin' veya 'user' olabilir
);


-- Hangi kullanıcının hangi filmi favorilediğini tutan tablo
CREATE TABLE User_Favorite (
    user_id INT NOT NULL,
    film_id INT NOT NULL,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    PRIMARY KEY (user_id, film_id), -- Aynı filmi iki kere favorileyemesin
    
    FOREIGN KEY (user_id) REFERENCES User(user_id) ON DELETE CASCADE,
    FOREIGN KEY (film_id) REFERENCES Film(film_id) ON DELETE CASCADE
);

















