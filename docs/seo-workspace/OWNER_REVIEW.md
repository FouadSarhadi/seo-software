# Try Sherlock with your site

This page covers project setup and the earlier preview. For current tab feedback, use the [short SR2 walkthroughs](SR2_OWNER_REVIEW.md).

**Already connected?** Open [Start Sherlock.bat](../../Start%20Sherlock.bat) and choose your existing project. If its Dashboard already shows a report, choose **Last 28 days** and open a losing page. Use **Sync GSC** when you need a new report. Renaming the app does not require another setup.

**Start with one site.** Open [Start Sherlock.bat](../../Start%20Sherlock.bat) and visit http://127.0.0.1:8766/. In Projects, enter your website and search for the market and language by name or code. Projects cover all devices. Choose **Connect GSC**. If you have a Desktop OAuth JSON file, right-click it in File Explorer, choose **Copy as path**, paste into Sherlock, then click **Continue with Google**. Select the matching property in Sherlock within five minutes and click **Use property**. Keep the 56-day first sync and choose **Last 28 days** in the report. Keep credentials on your machine. You can also use the Dashboard import option for saved reports.

**First Google connection.** In [Google Cloud](https://console.cloud.google.com/), select a dedicated project and [enable Search Console API](https://console.cloud.google.com/apis/library/searchconsole.googleapis.com). In [Google Auth Platform](https://console.cloud.google.com/auth/overview) set up the app name and email. For a personal account use External, keep the app in Testing and add your Google account under Audience > Test users. In Data Access use the Search Console read-only scope (`https://www.googleapis.com/auth/webmasters.readonly`). In [Clients](https://console.cloud.google.com/auth/clients) create a Desktop app client. Download its JSON immediately and keep it outside the repository. Never share the JSON or tokens. Google may request consent again in testing mode.

Compare Web search for those Pacific dates across all countries and devices. Project research defaults do not filter Google totals. Check one page and a query on it. Some queries are hidden, so their rows may not sum to the total.

**After the first sync.** In Dashboard, open **Search Console settings** and **Updates**. Manual is the default. Choose Daily or Weekly only if you want Sherlock to update the last 56 days while it is open. If a sync stops, choose **Resume**. If it fails or has gaps, choose **Retry**. You can still open the last complete report. GA4 has its own settings under Organic Traffic Insights.

**Use your own queries.** Open [Keyword Magic](OWNED_KEYWORDS.md), choose **Search Console keywords**, then **Explore site queries**. Try **Declining** and save a phrase to a list. A blank change means the comparison lacks daily evidence.

**Continue a search.** In **Extras → Search Discovery**, open **Search history**. Select a session, pick an uncollected phrase and choose **Review follow-up**. Enter the later results or upload saved pages from the same market, language, location and device. Confirm the actual market and time. Open **Keyword Magic** to use the combined suggestions. A dash means the search did not provide that measurement.

**Find a report.** Press **Ctrl+K** or use the top search box. Choose a project if asked. A website opens Domain Overview. A phrase opens Keyword Magic. Both use saved sources. If no source matches, follow the link to add one. On a phone, the menu button opens the report list.

**Prefer to explore first?** Open [Try Sherlock.bat](../../Try%20Sherlock.bat) and visit http://127.0.0.1:8767/. The practice banner links to fictional examples. Closing the server resets them. Try whichever task interests you. In **Research keywords**, use the sample phrase **خودرو** with **Find related keywords**. **Audit a sample site** uses two pages on this computer. Only the sample has a button to apply a fix. For your own site, make the change yourself before **Recrawl and verify**.

| Try | What you want to learn |
|---|---|
| Open your Dashboard and compare a period you know with Search Console. | Which page and query deserve attention first? Leave yourself a next step. |
| Research a Persian phrase for the Iranian market. | Which related searches would you keep? Save a few and use one in a plan or tracking list. |
| Check your own or the practice site for technical problems. | Which issue would you fix first? Find a page that shows it and see how you would confirm the fix. |

Tell me where you hesitated, which result you didn't trust, or what you expected to do next. A sentence or one screenshot is enough. Partial feedback is welcome. No pass/fail form.

The [beginner guide](Sherlock-Guide.docx) is optional. The numbered workbook and regression log are developer references.
