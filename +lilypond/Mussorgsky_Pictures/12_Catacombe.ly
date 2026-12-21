PicturesEinsCatacombe = {
\language "deutsch"

  \time 3/4
  \tempo "Largo"
  \key f \major
  \clef violin
  \relative c'' {
    % cl1 p17 1
    % FIXME: How to get two fermatas hovering over the multi-measure rest ?
    \mark #72
    R2.*11 |
    \mark #73
    <<
      {
        R2.*5 |
      }
      % Transposition adapted to clarinet (written in C, and partly wrong)
      \new CueVoice \transpose a, c \relative {
        \clef bass
        h,,2.\fermata^"Fagott" |
        b2.\fermata
        \mBreak
        
        % cl1 p17 2
        <<
          { 
            b'2~\fermata b8 r |
            e,2.~\p |
            e2. |
          } 
          {
            g'2~\fermata g8 r |
            a,2.~ |
            a2. |
          }
        >>
        \clef violin
      }
    >>
    e,,2.(\p\<^"Clar. a 2" |
    f2.) |
    a2.( |
    \mBreak
    
    % cl1 p17 3
    a2.) |
    f2.~\> |
    f4~ f8\! r r4 |
    \mark #74
    R2.*6 |
    <<
      {
        R2. |
        f2\!\fermata\pp^"Clar.I"
      }
      % Transposition adapted to clarinet (written in C)
      \new CueVoice \transpose a, c \relative {
        \clef bass
        fis2.^"Kontrafagott"\ff\>
        \clef violin
        s2.\!\hideNotes |
      }
    >>
    \bar "|."
  }
}

PicturesBassCatacombe = {
\language "deutsch"

  \time 3/4
  \tempo "Largo"
  \key f \major
  \clef violin
  \relative c'' {
    % clb p6 1
    \mark #72
    R2.*11 |
    \mark #73
    R2.*11 |
    \mark #74
    R2.*2
    <<
      {
        R2.*5 |
      }
      % Transposition adapted to clarinet (written in Es?)
      \new CueVoice \transpose a h \relative {
        \clef bass
        % Dynamics as written here is correct from score, wrong in cue notes
        g,2.~^"Fagott"\f\> |
        g2.~ |
        g2.~ |
        g2.\p |
        c2.\ff\fermata
        \clef violin
      }
    >>
    d,2\pp\fermata^"Clar.Bass." r4 |
    \bar "|."
  }
}
