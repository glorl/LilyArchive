PicturesEinsConMortuisInLinguaMortua = {
\language "deutsch"

  \time 6/4
  \tempo "Andante non troppo con lamento"
  \key f \major
  \clef violin
  \relative c'' {
    % cl1 p17 1
    \mark #75
    R1.*3 |
    <<
      {
        R1.*2 |
      }
      \new CueVoice \relative {
        r2 r4_"Clar.basso" r4 e\p( a |
        f4 e a f4~ f8) r r4 |
      }
    >>
    <<
      {
        R1.*1 |
        r4 cis,(^"Clar." d e-.) r r |
      }
      % Transposition adapted to clarinet (written in C)
      \new CueVoice \transpose a, c \relative {
        \mark #76
        r2 r4\fermata r fis'(^"Oboe" g |
        \mBreak
        
        % cl1 p18 1
        e) s2 s2. |
      }
    >>
    e2( f'8) r r2 r4 |
    R1.*3 |
    \mark #77
    dis1.--( |
    e4) r r r2 r4 |
    dis1.--( |
    e4) r r r2 r4\solo |
    \mark #78
    fis2.(\pEspress c2 cis4 |
    e4) r r r2 r4 |
    R1.*2
    fis1.~\pp |
    fis8 r r4 r r2 r4\fermata
    \bar "|."
  }
}

PicturesZweiConMortuisInLinguaMortua = {
\language "deutsch"

  \time 6/4
  \tempo "Andante non troppo con lamento"
  \key f \major
  \clef violin
  \relative c'' {
    % cl2 p17 1
    R1.*6 |
    \mBreak
    
    % cl2 p18 1
    r4 a,( b c?-.) r r |
    r4
    a( c'8) r r2 r4 |
    R1.*3 |
    f,,1.--( |
    a4) r r r2 r4 |
    f1.--( |
    \mBreak
    
    % cl2 p18 2
    a4) r r r2 r4 |
    R1.*4
    d'1.~\pp |
    d8 r r4 r r2 r4\fermata
    \bar "|."
  }
}

PicturesBassConMortuisInLinguaMortua = {
\language "deutsch"

  \time 6/4
  \tempo "Andante non troppo con lamento"
  \key f \major
  \clef violin
  \relative c'' {
    % clb p6 1
    \mark #75
    R1.*3 |
    r2 r4 r e,,\p( a |
    f4 e a f4~ f8) r r4 |
    \mark #76
    R1.\fermata |
    R1.*2 |
    \mBreak
    
    % clb p6 2
    r4 a( b g) a( b |
    g4) c( d a2.) |
    f'4( e d a) r r |
    \mark #77
    R1.*4 |
    \mark #78
    R1.*6 |
    % Magic taken from https://lsr.di.unimi.it/LSR/Item?id=10
    % for a fermata hovering over the last bar line
    \context Staff = "one" {
      \bar "|."
      \textEndMark \markup { \musicglyph "scripts.ufermata" }
    }
  }
}
