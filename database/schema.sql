-- schema.sql
-- Tüm tabloların CREATE komutları bu dosyada toplanır.

-- ----------------------------------------------------
-- 1. Ahmed Said Gülşen, SORUMLULUK ALANI: Film Tablosu
-- ----------------------------------------------------
CREATE TABLE Film (
    -- Birincil Anahtar (Primary Key)
    film_id INT PRIMARY KEY AUTO_INCREMENT,

    -- Yabancı Anahtarlar (Foreign Keys)
    director_id INT NOT NULL,
    country_id INT NOT NULL,

    -- Non-Key (Veri Alanları)
    title VARCHAR(255) NOT NULL,
    year INT,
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