PicturesEinsPromenade = {
\language "deutsch"

  \time 5/4
  \tempo "Moderato non tanto pesante"
  \key a \major
  \clef violin
  \relative c'' {
    % cl1 p8 1
    <<
      {
        R1*5/4 |
        \time 6/4
        R1*6/4 |
        \time 5/4
      }
      \new CueVoice \transpose c c \relative {
        r2_"Clar.basso" fis4\f cis' d |
        \time 6/4
        cis4 d fis, g gis a |
      }
    >>
    \time 5/4
    R1*5/4 |
    \mBreak
    
    % cl1 p8 2
    \time 6/4
    r2 fis4 e h cis |
    \mark #33
    \time 5/4
    a'4 h e, a8 h e,4 |
    \time 6/4
    h'8 cis a4 a' fis e8 d a4 |
    \time 5/4
    R1*5/4\rit
    \time 4/4
    R1

    % Magic taken from https://lsr.di.unimi.it/LSR/Item?id=10
    % for a fermata hovering over the last bar line
    \context Staff = "one" {
      \bar "|."
      \textEndMark \markup { \musicglyph "scripts.ufermata" }
    }
  }
}

PicturesZweiPromenade = {
\language "deutsch"

  \time 5/4
  \tempo "Moderato non tanto pesante"
  \key a \major
  \clef violin
  \relative c'' {
    % cl2 p8 1
    R1*5/4 |
    \time 6/4
    R1*6/4 |
    \time 5/4
    r2 a4\f^"Clar.II" e a |
    \mBreak
    
    % cl2 p8 2
    \time 6/4
    cis4 d d h h cis |
    \mark #33
    \time 5/4
    a'4 h e, a8 h e,4 |
    \time 6/4
    h'8 cis a4 a' fis e8 d a4 |
    \time 5/4
    R1*5/4\rit
    \time 4/4
    R1

    \bar "|."
  }
}

PicturesBassPromenade = {
\language "deutsch"

  \time 5/4
  \tempo "Moderato non tanto pesante"
  \key a \major
  \clef violin
  \relative c {
    % clb p4 1
    r2 fis4\f cis' d |
    \time 6/4
    cis4 d fis, g gis a |
    \time 5/4
    R1*5/4 |
    \time 6/4
    R1*6/4 |
    \mBreak
    
    % clb p4 2
    \mark #33
    \time 5/4
    r2 gis2 g4~ |
    \time 6/4
    g4 fis2~ fis4 gis a |
    \time 5/4
    R1*5/4\rit
    \time 4/4
    R1\fermata
    \bar "|."
  }
}
