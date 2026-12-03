// Public navigation, status, and core form lexicon.
const vocabulary = {
Home:["मुख्यपृष्ठ","मुखपृष्ठ"], About:["आमच्याविषयी","परिचय"],
"Online Services":["ऑनलाइन सेवा","ऑनलाइन सेवाएँ"], "Required Documents":["आवश्यक कागदपत्रे","आवश्यक दस्तावेज़"],
"How to Apply":["अर्ज कसा करावा","आवेदन कैसे करें"],"Track Application":["अर्जाचा मागोवा","आवेदन की स्थिति"],
"Verify Certificate":["प्रमाणपत्र पडताळणी","प्रमाणपत्र सत्यापन"],"Service Centres":["सेवा केंद्रे","सेवा केंद्र"],
"Contact Us":["संपर्क","संपर्क करें"],"Sign in":["प्रवेश करा","लॉग इन करें"],"Sign out":["बाहेर पडा","लॉग आउट"],
"Citizen Login":["नागरिक प्रवेश","नागरिक लॉगिन"],"Dashboard":["कार्यफलक","डैशबोर्ड"],
"Apply Online":["ऑनलाइन अर्ज","ऑनलाइन आवेदन"],"Domicile Certificate":["अधिवास प्रमाणपत्र","अधिवास प्रमाणपत्र"],
"Income Certificate":["उत्पन्न प्रमाणपत्र","आय प्रमाणपत्र"],"Applicant Details":["अर्जदाराची माहिती","आवेदक का विवरण"],
"Address Details":["पत्त्याची माहिती","पते का विवरण"],"Certificate Details":["प्रमाणपत्र माहिती","प्रमाणपत्र विवरण"],
"Supporting Documents":["पुरावा कागदपत्रे","सहायक दस्तावेज़"],"Declaration and Preview":["घोषणा आणि पूर्वावलोकन","घोषणा और पूर्वावलोकन"],
"Demonstration Payment":["प्रात्यक्षिक शुल्क","प्रदर्शन शुल्क"],"Acknowledgement":["पोचपावती","पावती"],
"Full name":["पूर्ण नाव","पूरा नाम"],"Address":["पत्ता","पता"],"Village or ward":["गाव किंवा प्रभाग","गाँव या वार्ड"],
"Completed residence years":["पूर्ण निवासी वर्षे","निवास के पूर्ण वर्ष"],"Annual income in whole rupees":["वार्षिक उत्पन्न पूर्ण रुपयांत","वार्षिक आय पूरे रुपयों में"],
"Self-employed":["स्वयंरोजगार","स्वरोज़गार"],"Save Draft":["मसुदा जतन करा","मसौदा सहेजें"],"Save and Continue":["जतन करा आणि पुढे जा","सहेजें और आगे बढ़ें"],
Previous:["मागे","पिछला"], "Submit":["सादर करा","जमा करें"],"Application reference":["अर्ज संदर्भ","आवेदन संदर्भ"],
"Tracking code":["मागोवा संकेतांक","ट्रैकिंग कोड"],"Certificate number":["प्रमाणपत्र क्रमांक","प्रमाणपत्र संख्या"],
"Email address":["ईमेल पत्ता","ईमेल पता"], Password:["संकेतशब्द","पासवर्ड"],"New User Registration":["नवीन नोंदणी","नया पंजीकरण"],
"Forgot Password":["संकेतशब्द विसरलात","पासवर्ड भूल गए"],"Service Centre Login":["सेवा केंद्र प्रवेश","सेवा केंद्र लॉगिन"],
"Officer Login":["अधिकारी प्रवेश","अधिकारी लॉगिन"],"Certificate type":["प्रमाणपत्र प्रकार","प्रमाणपत्र प्रकार"],
"Applicant consent recorded":["अर्जदाराची संमती नोंदवली","आवेदक की सहमति दर्ज"],"I declare these details are accurate":["ही माहिती अचूक असल्याचे मी घोषित करतो","मैं घोषणा करता हूँ कि विवरण सही हैं"],
"Complete the certificate fields and declaration":["प्रमाणपत्र माहिती आणि घोषणा पूर्ण करा","प्रमाणपत्र विवरण और घोषणा पूरी करें"],
"Enter a reason":["कारण लिहा","कारण दर्ज करें"],"Missing required documents":["आवश्यक कागदपत्रे अपूर्ण","आवश्यक दस्तावेज़ अनुपलब्ध"],
"Check the highlighted fields":["कृपया आवश्यक माहिती तपासा","कृपया आवश्यक विवरण जाँचें"],
"Invalid credentials":["प्रवेश माहिती चुकीची आहे","लॉगिन विवरण गलत हैं"],"Sign in required":["प्रवेश आवश्यक","लॉगिन आवश्यक"],
"Action is unavailable in this state":["या स्थितीत कृती उपलब्ध नाही","इस स्थिति में कार्रवाई उपलब्ध नहीं है"],
"Applicant consent is required":["अर्जदाराची संमती आवश्यक आहे","आवेदक की सहमति आवश्यक है"],
"Application or tracking code invalid":["अर्ज किंवा संकेतांक चुकीचा आहे","आवेदन या कोड अमान्य है"],
Draft:["मसुदा","मसौदा"],"Payment Pending":["शुल्क प्रलंबित","भुगतान लंबित"],Submitted:["सादर केले","जमा हुआ"],
"Under Verification":["पडताळणी सुरू","सत्यापन जारी"],"Correction Required":["दुरुस्ती आवश्यक","सुधार आवश्यक"],
Verified:["पडताळले","सत्यापित"],"Pending Approval":["मंजुरी प्रलंबित","स्वीकृति लंबित"],
Approved:["मंजूर","स्वीकृत"],"Signature Pending":["स्वाक्षरी प्रलंबित","हस्ताक्षर लंबित"],
Issued:["जारी केले","जारी"],Rejected:["नामंजूर","अस्वीकृत"],
identity:["ओळख पुरावा","पहचान प्रमाण"],address:["पत्ता पुरावा","पता प्रमाण"],
residence:["निवास पुरावा","निवास प्रमाण"],income:["उत्पन्न पुरावा","आय प्रमाण"],declaration:["स्वघोषणा","स्वघोषणा"],
};
export let lang = localStorage.getItem("language") || "en";
export const t = (key) => vocabulary[key]?.[{ mr:0, hi:1 }[lang]] || key;
export function setLanguage(value) {
  lang = value;
  document.documentElement.lang = value;
  localStorage.setItem("language", value);
}
setLanguage(lang);

