PicturesEinsBydlo = {
\language "deutsch"

  \time 2/4
  \tempo "Sempre moderato pesante"
  \key d \major
  \clef violin
  \relative c'' {
    % cl1 p10 1
    R2*9
    \mark #38
    R2*4
    <<
      {
        R2*7 |
      }
      % Transposition adapted to clarinet (written in C)
      \new CueVoice \transpose a, c \relative {
        \clef bass
        c'4(^"Tuba" e8) r |
        \mBreak
        
        % cl1 p10 2
        e4_"Tuba" e-- |
        d2~( |
        d4 his8) r |
        c4( g'8) g |
        d8-- h-- a4--( |
        g4~ g8) r |
        \clef violin
      }
    >>
    \mBreak
    
    % cl1 p10 3
    \mark #39
    c4--\mf\cresc a--\! |
    g4-- c,-- |
    c'4--^"simile" a-- |
    g4 c, |
    g'8-- e-- fis^"simile" d |
    e8 c c4 |
    \mBreak
    
    % cl1 p10 4
    \mark #40
    e4 c |
    e4 d |
    c'4 f, |
    e'4 fis |
    g8( h) f4 |
    \mark #41
    dis4 \pocoDim e8( h) |
    \mBreak
    
    % cl1 p10 5
    e4 e |
    e4 fis |
    cis2\< |
    d8 r h'4 |
    g4 fis8 d|
    \mark #42
    h8 r fis4~\fff |
    % Avoid line break here because otherwise the slur hangs empty
    fis8 a16 g fis8-- g |
    \mBreak
    
    % cl1 p10 6
    % By starting the " a 2" a bar later, we avoid the hanging slur
    fis8--^"a 2" h-- cis-- d-- |
    cis4-> h8-- r |
    e4->( h'8) r |
    e,4->(\pocoDim\> h'8) h |
    fis4-- e-- |
    \mBreak
    
    % cl1 p10 7
    d8( fis cis4-.) |
    h4--( a8 g |
    \mark #43
    fis8)\! r r4 |
    R2*3
    \mark #44
    R2*8 |
    \mark #45
    R2*6

    % Magic taken from https://lsr.di.unimi.it/LSR/Item?id=10
    % for a fermata hovering over the last bar line
    \context Staff = "one" {
      \bar "|."
      \textEndMark \markup { \musicglyph "scripts.ufermata" }
    }
  }
}

PicturesZweiBydlo = {
\language "deutsch"

  \time 2/4
  \tempo "Sempre moderato pesante"
  \key d \major
  \clef violin
  \relative c'' {
    % cl2 p10 1
    R2*14 |
    \mBreak

    % cl2 p10 2
    R2*6 |
    
    % cl2 p10 3
    \mark #39
    e,,4--\mf\cresc fis--\! |
    g4-- a-- |
    e4^"simile" fis |
    g4 a |
    e4-- fis-- |
    g4 a4 |
    \mBreak

    % cl2 p10 4
    \mark #40
    e4 a |
    e4 h'8( a)|
    e4 a |
    c'4 dis |
    e4 c |
    \mark #41
    h4 \pocoDim h |
    \mBreak

    % cl2 p10 5
    fis4 g |
    fis4 c' |
    ais2\< |
    h8 r fis'4 |
    e4 d |
    \mark #42
    h8 r fis4~\fff |
    % Avoid line break here because otherwise the slur hangs empty
    fis8 a16 g fis8-- g |
    \mBreak
    
    % cl2 p10 6
    R2*25 |

  }
}

PicturesBassBydlo = {
\language "deutsch"

  \time 2/4
  \tempo "Sempre moderato pesante"
  \key d \major
  \clef violin
  \relative c'' {
    % clb p4 1
    R2*9
    \mark #38
    R2*4
    <<
      {
        R2*7 |
      }
      % Transposition adapted to clarinet (written in C)
      \new CueVoice \transpose a, c \relative {
        \clef bass
        c'4(^"Tuba" e8) r |
        e4 e-- |
        d2~( |
        d4 his8) r |
        c4( g'8) g |
        d8-- h-- a4--( |
        g4~ g8) r |
        \clef violin
      }
    >>
    e,,4--\mf\cresc fis--\! |
    g4-- a-- |
    e4-- fis-- |
    g4-- a-- |
    e4-- fis-- |
    % Extra accidentals make no sense here (no gis/ais but loads of g/a around)
    g4-- a-- |
    \mBreak
    
    % clb p4 3
    \mark #40
    e4 a |
    e4 a |
    e4 a |
    a4 h |
    h4 a |
    \mark #41
    h4 \pocoDim e |
    e4 e |
    \mBreak
    
    % clb p4 4
    e4 fis |
    fis4\< cis |
    fis4 fis, |
    h4 ais |
    \mark #42
    h8\! r fis'4~\fff |
    fis8 a16 g fis8-- g-- |
    \mBreak
    
    % clb p5 1
    fis8-- h-- cis-- d-- |
    cis4-> h8-- r |
    e,,8 g h d |
    e,8\pocoDim\> g h d  |
    fis'4-- e-- |
    \mBreak
    
    % clb p5 2
    d8( fis cis4-.) |
    h4-- a8( g |
    \mark #43
    fis8)\! r r4 |
    R2*3
    \mark #44
    R2*6 |
    <<
      {
        R2*2 |
      }
      % Transposition adapted to clarinet (written in Bb ??) 
      \new CueVoice \transpose a b \relative {
        r4 eis~\mp^"Horn m.Dämpfer" |
        \mBreak

        % clb p5 3
        eis8 gis16 fis eis8 fis |
      }
    >>
    \mark #45
    R2*2 |
    r4 fis4~\pp\solo^"Clar.Bass" |
    fis8 r r4 |
    R2*2 |
    \bar "|."
  }
}
