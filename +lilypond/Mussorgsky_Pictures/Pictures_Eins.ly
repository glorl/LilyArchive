PicturesEinsCastello = {
\language "deutsch"
  \compressEmptyMeasures
  \time 6/8
  \tempo "Andante"
  \key d \major
  \clef violin
  \relative c'' {
    % cl1 p6 1
    \mark #19
    R2.*6 |
    \mark #20
    R2.*7 |
    
    \mark #21
    
    
    R2.*6 |
    \mBreak

    % cl1 p6 2
    \mark #22
    R2.*10 |
    \mark #23
    <<
      {
        R2.*6 |
      }
      % Transposition adapted to clarinet (written in C)
      \new CueVoice \transpose a, c \relative {
        e''4\p^"Vl.I" e8 fis8.( e16) dis8 |
        e4 e8 fis8.( e16) dis8 |
        e4.-- d--\<( |
        a'4.--~\! a8 gis-- fis) |
        e4.-- gis-- |
        \mBreak

        % cl1 p6 3
        fis4.-- e-- |
      }
    >>
    cis2.(\p |
    ais2.) |
    h4.--( d,4) r8 |
    \mark #24
    \repeat unfold 4 e'4.-- |
    e4.(\< c\! |
    \mBreak
    
    % cl1 p6 4
    c'4. h8 c a |
    g4.)\> h4.( |
    a8 h fis g fis g)\! |
    cis,2.( |
    ais2.) |
    \mark #25 h4.( fis4) r8 |
    R2.*4 |
    \mBreak
    
    % cl1 p6 5
    fis,2.~(^"a 2" |
    fis4. g |
    fis4. h~ |
    h4.) r4 r8 |
    \mark #26 |
    R2.*2 |
    dis'4.~(\mf\<  dis8 d dis) |
    e4( h'8) e,4\! r8 |
    \mBreak
    
    % cl1 p6 6
    cis2.~(\f\> |
    cis2. |
    \mark #27 h8)\pp r r r4 r8 |
    R2.*2 
    r4 r8 h'4.(\mf\> |
    a4. g |
    fis8)\! r r r4 r8 |
    \mBreak
    
    % cl1 p7 1
    R2.*2 |
    \mark #28
    r4 r8 r4 fis,8(\espress |
    h2.~ |
    h8 d cis \appoggiatura {h16 cis16} h8 g h) |
    h8.( g'16) h,8 h4.~ |
    h4. r4 r8 |
    \mBreak
    
    % cl1 p7 2
    c4.~(\< c8 h c) |
    cis8.( gis'16) cis,8 cis4 r8 |
    dis4.~( dis8 d dis) |
    e8.( h'16) e,8\! e4 r8 |
    \mark #29
    cis2.~\f\> |
    \mBreak
    
    % cl1 p7 3
    cis2. \!|
    fis4._\markup{\dynamic p \italic Soli} eis8( e eis) |
    fis4. eis8( e eis) |
    fis4.( eis) |
    e4.(\< h'\> |
    \mBreak
    
    % cl1 p7 4
    a4. g8 h g) |
    cis,2.(\p |
    ais2.) |
    R2. |
    \mark #30
    R2.*7 |
    \mark #31
    <<
      {
        R2.*2 |
      }
      % Transposition adapted to clarinet (written in Es)
      \new CueVoice \transpose a dis \relative {
        r4^"Sax Alto" r8 r4 c''8(\pp\espress |
        \mBreak
        f2.) |
      }
    >>
    fis,4.(\pp\<^"Clar.I" g |
    d'4.~d4\> c8 |
    h8 ais) \! r r4 r8 |
    R2.* 2 |
    \mark #32
    R2.*6 |
    % Magic taken from https://lsr.di.unimi.it/LSR/Item?id=10
    % for a fermata hovering over the last bar line
    \context Staff = "one" {
      \bar "|."
      \textEndMark \markup { \musicglyph "scripts.ufermata" }
    }
  }
}
