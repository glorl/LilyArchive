ternaer = #(define-music-function (parser location ) ()
   #{
       \mark \markup {
        \line \general-align #X #LEFT {
          \score {                     % 2nd column in line
            \new Staff \with {
              fontSize = -3
              \override StaffSymbol.staff-space = #(magstep -3)
              \override StaffSymbol.line-count = #0
              \override VerticalAxisGroup.Y-extent = #'(-0.85 . 4)
            }

            {
              \relative c' { \stemUp \override Score.SpacingSpanner.common-shortest-duration = #(ly:make-moment 3/16)
              b'8[ b8] }
             
%             \override Score.SpacingSpanner.strict-note-spacing = ##t
              \once \override Score.TextScript.Y-offset = #-0.4
              s4.^\markup{ \halign #-1 \italic "=" }
              
              \relative c' { \stemUp \override Score.SpacingSpanner.common-shortest-duration = #(ly:make-moment 3/16)
              \tuplet 3/2 { b'4 b8 }
          }
            } 
            
            \layout {
              ragged-right= ##t
              indent = 0
              \context {
                \Staff
                \remove "Clef_engraver"
                \remove "Time_signature_engraver"
              }
            } % layout end

          } % Score end

        } % line end
    } % markup end
   #})

mBreak = { \break }
pBreak = { \pageBreak }

pCresc = _\markup { \dynamic p \italic "cresc." }
mfDim = _\markup { \dynamic mf \italic "dim." }
fCantabile = _\markup { \dynamic f \italic "cantabile" }
smorz = _\markup { \italic "smorz." }
sempreFf = _\markup { \italic "sempre" \dynamic ff }
ffSempre = _\markup { \dynamic ff \italic "sempre" }
sempreFff = _\markup { \italic "sempre" \dynamic fff }
pocoF = _\markup { \italic "poco" \dynamic f }
ffz = _\markup { \dynamic { ffz } }
ffp = _\markup { \dynamic { ffp } }
crescMolto = _\markup { \italic "cresc. molto" }
pMoltoCresc = _\markup { \dynamic p \italic "molto cresc." }
sempreCresc = _\markup { \italic "sempre cresc." }
ppEspr = _\markup { \dynamic pp \italic "espr." }
ppiuEspress = _\markup { \dynamic p \italic "più espress." }
pocoCresc = _\markup { \italic "poco cresc." }
espress = _\markup { \italic "espress." }
mfEspress = _\markup { \dynamic mf \italic "espress." }
pEspress = _\markup { \dynamic p \italic "espress." }
string = ^\markup { \italic "string." }
stringendo = ^\markup { \italic "stringendo" }
pocoString = ^\markup { \italic "poco string." }
sempreStringendo = ^\markup { \italic "sempre stringendo" }
sempreString = ^\markup { \italic "sempre string." }
tuttaForza = _\markup { \italic "tutta forza" }
allargando = _\markup { \italic "allargando" }
pocoMenoMosso = ^\markup { \italic \bold {"Poco meno mosso."} }
rit = ^\markup { \italic {"rit."} }
rall = ^\markup { \italic {"rall."} }
riten = ^\markup { \italic {"riten."} }
ritATempo = ^\markup { \center-align \italic {"  rit. a tempo"} }
aTempo = ^\markup { \italic {"a tempo"} }
moltoRit = ^\markup { \italic {"molto rit."} }
pocoRit = ^\markup { \italic {"poco rit."} }
pocoRiten = ^\markup { \italic {"poco riten."} }
sec = ^\markup { \italic {"sec."} }
pocoRall = ^\markup { \italic {"poco rall."} }
pocoAPocoRall = ^\markup { \italic {"poco a poco rall."} }
pocoAPocoAccel = ^\markup { \italic {"poco a poco accel."} }
pocoAPocoAccelAlD = ^\markup { \italic {"poco a poco accel. al D"} }
sempreAccel = ^\markup { \italic {"sempre accel."} }
solo = ^\markup { "Solo" }
piuF = _\markup { \italic "più" \dynamic f }
piuP = _\markup { \italic "più" \dynamic p }
lento = ^\markup { \italic "Lento" }
accel = ^\markup { \bold { "accel." } }
tempoPrimo = ^\markup { \italic { "Tempo I" } }
