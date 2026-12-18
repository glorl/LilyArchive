\version "2.24.0"

\header {
  title = "Tallulah"
  composer = "Sonata Arctica"
  instrument = "5-Saiter Bass (Bb Eb Ab Db Gb)"
}

bassTuning = \stringTuning <fis, cis, gis,, dis,, ais,,,>

verseTwo = {
  \mark \markup { \bold "Verse 2" }
  \repeat volta 2 {
    gis,4.\3 gis,8\3 gis,4\3 gis,8\3 ais,\3 |
    b,4.\3 b,8\3 b,4\3 b,8\3 c\3 |
    cis4.\3 cis8\3 cis4.\3 cis8\3 |
    fis,4.\4 fis,8\4 fis,2\4 |
  }
}

chorusTwoPartOne = {
  \mark \markup { \bold "Chorus 2 Part 1" }
  e,4.\4 e,8\4 fis,4.\4 fis,8\4 |
  gis,4.\3 gis,8\3 gis,4\3 gis,8\3 fis,\4 |
  e,4.\4 e,8\4 fis,4.\4 fis,8\4 |
  gis,4.\3 gis,8\3 gis,4\3 gis,8\3 fis,\4 |
  e,4.\4 e,8\4 fis,4.\4 fis,8\4 |
  b,4\3 ais,\3 gis,\3 fis,\4 |
  e,4.\4 e,8\4 e,4.\4 e,8\4 |
  fis,4.\4 fis,8\4 fis,2\4 |
}

chorusTwoPartTwo = {
  \mark \markup { \bold "Chorus 2 Part 2" }
  b,4.\3 b,16\3 b,\3 fis,8\4 fis,\4 fis,4\4 |
  cis4.\3 cis16\3 cis\3 gis,8\3 gis,\3 gis,\3 ais,\3 |
  b,4.\3 b,16\3 b,\3 fis,8\4 fis,\4 fis,4\4 |
  e,4\4 fis,\4 gis,\3 ais,\3 |
  b,4.\3 b,16\3 b,\3 fis,8\4 fis,\4 fis,4\4 |
  cis4.\3 cis16\3 cis\3 gis,8\3 gis,\3 gis,\3 ais,\3 |
  b,4.\3 b,16\3 b,\3 fis,8\4 fis,\4 fis,4\4 |
  \time 6/4
  e,4\4 fis,\4 gis,1\3 |
  \time 4/4
}

bridge = {
  \mark \markup { \bold "Bridge" }
  cis,4.\5 cis,8\5 cis,4\5 cis,8\5 dis,\4 |
  e,4.\4 e,8\4 e,4\4 e,8\4 fis,\4 |
  gis,4.\3 gis,8\3 gis,4\3 gis,8\3 ais,\3 |
  b,4.\3 b,8\3 b,2\3 |
  cis,4.\5 cis,8\5 cis,4\5 cis,8\5 dis,\4 |
  e,4.\4 e,8\4 e,4\4 e,8\4 fis,\4 |
  gis,4.\3 gis,8\3 gis,2\3 |
  fis,4.\4 fis,8\4 fis,2\4 |
  e,1\4 |
}

guitarSolo = {
  \mark \markup { \bold "Guitar Solo" }
  \repeat volta 2 {
    gis,4.\3 gis,8\3 gis,4\3 gis,8\3 ais,\3 |
    b,4.\3 b,8\3 b,4\3 b,8\3 c\3 |
    cis4.\3 cis8\3 cis4.\3 cis8\3 |
    fis,4.\4 fis,8\4 fis,2\4 |
  }
}

chorusThreePartOne = {
  \mark \markup { \bold "Chorus 3 Part 1" }
  \chorusTwoPartOne
}

chorusThreePartTwo = {
  \mark \markup { \bold "Chorus 3 Part 2" }
  \repeat volta 2 {
    b,4.\3 b,16\3 b,\3 fis,8\4 fis,\4 fis,4\4 |
    cis4.\3 cis16\3 cis\3 gis,8\3 gis,\3 gis,\3 ais,\3 |
    b,4.\3 b,16\3 b,\3 fis,8\4 fis,\4 fis,4\4 |
    e,4\4 fis,\4 gis,\3 ais,\3 |
  }
}

chorusThreePartThree = {
  \mark \markup { \bold "Chorus 3 Part 3" }
  b,4\3 b,8\3 b,16\3 b,\3 fis,8\4 fis,\4 fis,4\4 |
  cis4.\3 cis16\3 cis\3 gis,8\3 gis,\3 gis,\3 ais,\3 |
  b,4.\3 b,16\3 b,\3 fis,8\4 fis,\4 fis,4\4 |
  e,4\4 fis,\4 gis,\3 ais,\3 |
  b,4.\3 b,16\3 b,\3 fis,8\4 fis,\4 fis,4\4 |
  cis4.\3 cis16\3 cis\3 gis,8\3 gis,\3 gis,\3 ais,\3 |
  b,4.\3 b,16\3 b,\3 fis,8\4 fis,\4 fis,4\4 |
  r1 |
}

bassMusic = {
  \clef "bass_8"
  \time 4/4
  \tempo 4 = 75
  \verseTwo \break
  \chorusTwoPartOne \break
  \chorusTwoPartTwo \break
  \bridge \break
  \guitarSolo \break
  \chorusThreePartOne \break
  \chorusThreePartTwo \break
  \chorusThreePartThree
  \bar "|."
}

\score {
  <<
    \new Staff {
      \set Staff.midiInstrument = "electric bass (finger)"
      \bassMusic
    }
    \new TabStaff {
      \set TabStaff.stringTunings = \bassTuning
      \set TabStaff.tablatureFormat = #fret-number-tablature-format-banjo
      \bassMusic
    }
  >>
  \layout {
    \context {
      \Score
      \override RehearsalMark.self-alignment-X = #LEFT
    }
  }
  \midi { }
}
